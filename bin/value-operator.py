#!/usr/bin/env python3
"""Operator-only canonical real-use value evidence recorder.

This is deliberately not an HTTP API.  A human operator must run it locally
after a real task and explicitly confirm the three anti-fabrication facts:
real human, post-baseline, and not a replay.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORKSPACE = Path("/Users/xiamingxing/Workspace")
CANONICAL_RECORDER = WORKSPACE / "bin/ssot/value-recorder.py"
DEFAULT_BASELINE = WORKSPACE / ".omo/state/value-baselines/value-recorder-baseline-20260919-unique-exec.json"
DEFAULT_EVIDENCE = WORKSPACE / ".omo/_delivery/ingress/value-evidence.jsonl"
SHA256_RE = re.compile(r"^sha256:[a-f0-9]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def authority_digest(value: Any) -> str:
    # PrincipalAuthority.digest_receipt intentionally uses json.dumps default
    # separators; this is a cross-repo compatibility contract, not an oversight.
    payload = json.dumps(value, sort_keys=True, allow_nan=False)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON {path}: {exc}") from exc


def atomic_append_line(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=f".{path.stem}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        lock_path = path.with_suffix(path.suffix + ".lock")
        with lock_path.open("a+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            with path.open("a", encoding="utf-8") as evidence:
                evidence.write(line)
                evidence.flush()
                os.fsync(evidence.fileno())
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def load_recorder():
    spec = importlib.util.spec_from_file_location("canonical_value_recorder", CANONICAL_RECORDER)
    if spec is None or spec.loader is None:
        raise ValueError("canonical value recorder unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp is missing")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_authority(receipt: Any, principal_id: str) -> str:
    if not isinstance(receipt, dict):
        raise ValueError("authority receipt must be a JSON object")
    required = {
        "principal_id", "authority_ref", "credential_digest",
        "membership_version", "verified_at", "expires_at",
        "authority_receipt_digest",
    }
    missing = sorted(required - set(receipt))
    if missing:
        raise ValueError(f"authority receipt missing fields: {missing}")
    if receipt["principal_id"] != principal_id:
        raise ValueError("authority receipt principal does not match operator principal")
    digest = authority_digest({
        "principal_id": receipt["principal_id"],
        "authority_ref": receipt["authority_ref"],
        "credential_digest": receipt["credential_digest"],
        "membership_version": receipt["membership_version"],
    })
    if digest != receipt["authority_receipt_digest"]:
        raise ValueError("authority receipt digest mismatch")
    now = datetime.now(timezone.utc)
    if parse_time(receipt["verified_at"]) > now:
        raise ValueError("authority receipt verified_at is in the future")
    if now > parse_time(receipt["expires_at"]):
        raise ValueError("authority receipt is expired; obtain a fresh principal authority receipt")
    if not SHA256_RE.fullmatch(str(receipt["authority_receipt_digest"])):
        raise ValueError("authority receipt digest is malformed")
    return str(receipt["authority_receipt_digest"])


def validate_decision_evidence(path: Path, decision_id: str, principal_id: str) -> str:
    evidence = load_json(path)
    if not isinstance(evidence, dict):
        raise ValueError("decision evidence must be a JSON object")
    if evidence.get("decision_persisted") is not True:
        raise ValueError("decision evidence must prove decision_persisted=true")
    if evidence.get("decision_id") != decision_id:
        raise ValueError("decision evidence decision_id mismatch")
    if evidence.get("principal_id") != principal_id:
        raise ValueError("decision evidence principal mismatch")
    if evidence.get("source_class") not in (None, "real_human"):
        raise ValueError("decision evidence source_class must be real_human")
    raw = path.read_bytes()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def reject_replay(evidence_path: Path, run_id: str, scene_id: str, decision_id: str) -> None:
    if not evidence_path.exists():
        return
    for line_number, line in enumerate(evidence_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"authoritative evidence line {line_number} is invalid JSON") from exc
        if (
            item.get("schema") == "value-evidence/v2"
            and item.get("run_id") == run_id
            and item.get("scene_id") == scene_id
            and item.get("decision_id") == decision_id
        ):
            raise ValueError(f"replay rejected: v2 evidence already exists at line {line_number}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", required=True, type=int, help="human review seconds")
    parser.add_argument("--saved", required=True, type=int, help="estimated saved seconds")
    parser.add_argument("--verdict", required=True, choices=("accepted", "modified"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--scene-id", required=True)
    parser.add_argument("--decision-id", required=True)
    parser.add_argument("--principal-id", default="principal:xiamingxing")
    parser.add_argument("--authority-receipt", required=True, type=Path)
    parser.add_argument("--decision-evidence", required=True, type=Path)
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE), type=Path)
    parser.add_argument("--evidence", default=str(DEFAULT_EVIDENCE), type=Path)
    parser.add_argument("--confirm-real-human-post-baseline", action="store_true")
    args = parser.parse_args()

    try:
        for name, value in (("run_id", args.run_id), ("scene_id", args.scene_id), ("decision_id", args.decision_id)):
            if not ID_RE.fullmatch(str(value)):
                raise ValueError(f"{name} has an unsafe format")
        if not args.confirm_real_human_post_baseline:
            raise ValueError("missing explicit --confirm-real-human-post-baseline")
        receipt = load_json(args.authority_receipt)
        authority_digest = validate_authority(receipt, args.principal_id)
        decision_digest = validate_decision_evidence(args.decision_evidence, args.decision_id, args.principal_id)
        recorder = load_recorder()
        baseline = load_json(args.baseline)
        copied = {key: value for key, value in baseline.items() if key != "digest"}
        expected = "sha256:" + hashlib.sha256(canonical_json(copied).encode("utf-8")).hexdigest()
        if baseline.get("digest") != expected:
            raise ValueError("baseline digest mismatch")
        episode = recorder.record_episode(
            review_seconds=args.review,
            saved_seconds=args.saved,
            verdict=args.verdict,
            run_id=args.run_id,
            scene_id=args.scene_id,
            decision_id=args.decision_id,
            principal_id=args.principal_id,
            authority_receipt_digest=authority_digest,
            baseline_id=baseline.get("baseline_id"),
            baseline=baseline,
        )
        episode["decision_evidence_sha256"] = decision_digest
        reject_replay(args.evidence, args.run_id, args.scene_id, args.decision_id)
        if not episode.get("qualifying"):
            raise ValueError(
                f"record is not qualifying: net_saved_seconds={episode.get('net_saved_seconds')}; "
                "minimum qualifying net saving is 60 seconds"
            )
        atomic_append_line(args.evidence, episode)
        print(json.dumps({"status": "appended", "episode": episode}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "rejected", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
