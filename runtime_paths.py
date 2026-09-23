"""Resolve immutable code and mutable runtime paths for the dashboard."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parent
STATE_ROOT_ENV = "ZHIXING_DASHBOARD_STATE_ROOT"
LEGACY_DOC_PUBLISH_ENV = "ZHIXING_DASHBOARD_LEGACY_DOC_PUBLISH"


def resolve_state_root(
    environ: Mapping[str, str] | None = None,
    *,
    code_root: Path = CODE_ROOT,
) -> Path:
    """Return the dashboard-owned mutable state root.

    Development remains backwards compatible when the environment variable is
    absent.  A deployment-provided value must be absolute so a changed working
    directory can never redirect runtime writes into the checked-out code tree.
    """

    env = os.environ if environ is None else environ
    raw = env.get(STATE_ROOT_ENV, "").strip()
    if not raw:
        return code_root.resolve()
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        raise RuntimeError(f"{STATE_ROOT_ENV} must be absolute")
    resolved = candidate.resolve()
    try:
        resolved.relative_to(code_root.resolve())
    except ValueError:
        return resolved
    raise RuntimeError(f"{STATE_ROOT_ENV} must be outside the dashboard code root")


def legacy_doc_publication_enabled(environ: Mapping[str, str] | None = None) -> bool:
    """Legacy publication is disabled unless the operator opts in exactly."""

    env = os.environ if environ is None else environ
    return env.get(LEGACY_DOC_PUBLISH_ENV, "") == "1"


STATE_ROOT = resolve_state_root()
