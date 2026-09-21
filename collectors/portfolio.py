"""Portfolio collector — reads BET ledger from GitHub or local filesystem."""

from __future__ import annotations

import hashlib
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

from collectors.base import DataCollector, CollectionError
from collectors.registry import register

WORKSPACE = Path("/Users/xiamingxing/Workspace")
GH = "/opt/homebrew/bin/gh"
PYTHON = "/Users/xiamingxing/.local/share/zhixing-dashboard/.venv/bin/python"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _redact_secrets(text: str) -> str:
    """Simple secret redaction — replace with shared probe_utils if available."""
    try:
        from probe_utils import redact_secrets
        return redact_secrets(text)
    except ImportError:
        return text


def _text(value) -> str | None:
    if not isinstance(value, str):
        return None
    return _redact_secrets(value[:2048])


def _refs(value, limit: int = 100) -> list[str]:
    if not isinstance(value, list):
        return []
    return [safe for item in value[:limit] if (safe := _text(item)) is not None]


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _run_cmd(argv: list[str], timeout: int = 20) -> str:
    """Run a command and return stdout."""
    import subprocess
    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(argv)}: {result.stderr[:200]}")
    return result.stdout.strip()


@register("portfolio", timeout=48)
class PortfolioCollector(DataCollector):
    """Collects BET portfolio data from GitHub or local ledger."""

    name = "portfolio"

    def collect(self) -> dict:
        local_ledger_path = WORKSPACE / "docs/plans/3y-bet-ledger.yaml"
        ref = None
        raw = None
        source_uri = None

        # Try GitHub first
        try:
            ref = _run_cmd([GH, "api", "repos/starlink-awaken/omostation/commits/main", "--jq", ".sha"], timeout=10)
            if not re.fullmatch(r"[a-f0-9]{40}", ref):
                raise ValueError("invalid main commit identity")
            raw = _run_cmd([GH, "api", f"repos/starlink-awaken/omostation/contents/docs/plans/3y-bet-ledger.yaml?ref={ref}",
                           "-H", "Accept: application/vnd.github.raw+json"], timeout=25)
            source_uri = f"github://starlink-awaken/omostation@{ref}/docs/plans/3y-bet-ledger.yaml"
        except Exception:
            # Fallback to local
            if not local_ledger_path.is_file():
                raise CollectionError("portfolio", "No ledger found (GitHub failed, local missing)")
            try:
                head_ref = _run_cmd(["git", "rev-parse", "HEAD"], timeout=5)
                if head_ref and re.fullmatch(r"[a-f0-9]{40}", head_ref.strip()):
                    ref = head_ref.strip()
                else:
                    ref = "0" * 40
            except Exception:
                ref = "0" * 40
            raw = local_ledger_path.read_text(encoding="utf-8")
            source_uri = f"workspace://docs/plans/3y-bet-ledger.yaml@{ref[:12]}"

        ledger = yaml.safe_load(raw)
        if not isinstance(ledger, dict):
            raise CollectionError("portfolio", "Ledger is not a dict")

        bets = ledger.get("bets", [])
        if not isinstance(bets, list):
            raise CollectionError("portfolio", "bets is not a list")

        projected_bets = [self._project_bet(b) for b in bets if isinstance(b, dict)]
        open_bets = [b for b in projected_bets if b.get("status") not in ("done", "failed")]

        raw_bytes = raw.encode()
        return {
            "state": "OBSERVED",
            "source": source_uri,
            "sha": ref,
            "ledger_sha256": _digest(raw_bytes),
            "actual": len(projected_bets),
            "declared": ledger.get("meta", {}).get("total_bets"),
            "counts": dict(Counter(b.get("status", "unknown") for b in projected_bets)),
            "nonterminal": open_bets,
            "bet_records": projected_bets,
            "vision": self._project_vision(ledger.get("vision")),
            "objectives": [o for o in [self._project_objective(i) for i in (ledger.get("objectives") or [])[:30]] if o is not None],
            "campaigns": [c for c in [self._project_campaign(i) for i in (ledger.get("campaigns") or [])[:30]] if c is not None],
            "milestones": [m for m in [self._project_milestone(i) for i in (ledger.get("milestones") or [])[:100]] if m is not None],
            "coverage": {
                "nonterminal": len(open_bets),
                "canonical_complete": sum(1 for b in open_bets if self._is_complete(b)),
                "sha256": _digest(raw_bytes),
            },
            "observed_at": _now(),
        }

    def validate(self, data: dict) -> bool:
        """Validate portfolio data has required structure."""
        if not isinstance(data.get("actual"), int):
            return False
        if not isinstance(data.get("bet_records"), list):
            return False
        if data.get("actual") != len(data.get("bet_records", [])):
            return False
        return True

    @staticmethod
    def _project_bet(bet: dict) -> dict:
        if not isinstance(bet, dict):
            return {}
        return {
            "id": bet.get("id"),
            "title": bet.get("title"),
            "status": bet.get("status", "unknown"),
            "track": bet.get("track"),
            "appetite": bet.get("appetite"),
        }

    @staticmethod
    def _project_vision(value) -> dict:
        if not isinstance(value, dict):
            return {}
        return {k: _text(value.get(k)) for k in ("id", "horizon_end", "owner", "statement", "strategy_ref")}

    @staticmethod
    def _project_objective(value) -> dict | None:
        if not isinstance(value, dict):
            return None
        return {
            "id": value.get("id"),
            "owner": value.get("owner"),
            "statement": value.get("statement"),
        }

    @staticmethod
    def _project_campaign(value) -> dict | None:
        if not isinstance(value, dict):
            return None
        return {
            "id": value.get("id"),
            "title": value.get("title"),
            "status": value.get("status"),
        }

    @staticmethod
    def _project_milestone(value) -> dict | None:
        if not isinstance(value, dict):
            return None
        return {
            "id": value.get("id"),
            "campaign_ref": value.get("campaign_ref"),
            "status": value.get("status"),
        }

    @staticmethod
    def _is_complete(bet: dict) -> bool:
        binding = bet.get("portfolio_binding", {})
        return bool(binding.get("campaign_ref") and binding.get("objective_refs"))
