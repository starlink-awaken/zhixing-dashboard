"""Deployment boundary tests for immutable code and mutable dashboard state."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run_python(source: str, *, state_root: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["ZHIXING_DASHBOARD_STATE_ROOT"] = str(state_root)
    env.pop("ZHIXING_DASHBOARD_LEGACY_DOC_PUBLISH", None)
    return subprocess.run(
        [sys.executable, "-c", source],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_state_root_relocates_all_dashboard_owned_runtime_files(tmp_path):
    state_root = tmp_path / "state"
    result = _run_python(
        """
import json
import live_server
import orchestrator
import runtime_paths

print(json.dumps({
    "state_root": str(runtime_paths.STATE_ROOT),
    "current": str(orchestrator.CURRENT),
    "dist": str(orchestrator.DIST_DIR),
    "page": str(orchestrator.PAGE),
    "snapshot": str(live_server.SNAPSHOT_PATH),
    "live_page": str(live_server.PAGE_PATH),
    "refresh_log": str(live_server.DEFAULT_SOURCES["dashboard_refresh"]),
}))
""",
        state_root=state_root,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload == {
        "state_root": str(state_root.resolve()),
        "current": str(state_root / "current.json"),
        "dist": str(state_root / "dist"),
        "page": str(state_root / "index.html"),
        "snapshot": str(state_root / "current.json"),
        "live_page": str(state_root / "dist" / "index.html"),
        "refresh_log": str(state_root / "refresh.jsonl"),
    }


def test_fresh_process_instantiates_every_registered_collector(tmp_path):
    result = _run_python(
        """
import json
from orchestrator import RefreshOrchestrator

registry = RefreshOrchestrator().registry
collectors = registry.all()
print(json.dumps({
    "registered": sorted(registry.names()),
    "instantiated": sorted(collector.name for collector in collectors),
    "personal_timeout": next(
        collector.timeout for collector in collectors
        if collector.name == "personal_value_truth"
    ),
}))
""",
        state_root=tmp_path / "state",
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["registered"]
    assert payload["instantiated"] == payload["registered"]
    assert payload["personal_timeout"] == 90


def test_state_root_publish_does_not_write_code_tree_or_legacy_page(tmp_path):
    state_root = tmp_path / "state"
    legacy_page = tmp_path / "legacy" / "dashboard.html"
    legacy_page.parent.mkdir()
    result = _run_python(
        f"""
from pathlib import Path
import orchestrator

orchestrator.LEGACY_DOC_PAGE = Path({str(legacy_page)!r})
orchestrator.RefreshOrchestrator().publish({{"source_states": {{}}}})
""",
        state_root=state_root,
    )

    assert result.returncode == 0, result.stderr
    assert (state_root / "current.json").is_file()
    assert (state_root / "index.html").is_file()
    assert (state_root / "dist" / "current.json").is_file()
    assert (state_root / "dist" / "index.html").is_file()
    assert not legacy_page.exists()
    assert not (ROOT / "current.json").exists()
    assert not (ROOT / "index.html").exists()


def test_relative_state_root_fails_closed(tmp_path):
    result = _run_python("import runtime_paths", state_root=Path("relative-state"))

    assert result.returncode != 0
    assert "ZHIXING_DASHBOARD_STATE_ROOT must be absolute" in result.stderr


def test_state_root_inside_code_tree_fails_closed():
    result = _run_python("import runtime_paths", state_root=ROOT / "runtime-state")

    assert result.returncode != 0
    assert "must be outside the dashboard code root" in result.stderr


def test_projection_paths_are_owned_by_the_external_state_root(tmp_path):
    state_root = tmp_path / "state"
    result = _run_python(
        """
import json
import runtime_paths

print(json.dumps({
    "pointer": str(runtime_paths.PROJECTION_POINTER),
    "revisions": str(runtime_paths.PROJECTION_REVISIONS),
}))
""",
        state_root=state_root,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "pointer": str(state_root / "current-revision.json"),
        "revisions": str(state_root / "revisions"),
    }
