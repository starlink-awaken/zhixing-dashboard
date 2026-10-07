"""Pure-fixture diagnostic health and revision binding regression tests."""
import copy
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
import orchestrator
import refresh
from collectors.workflow import WorkflowCollector
from collectors.scheduler import SchedulerCollector


def diagnostic(name, healthy=False):
    if name == "workflow":
        return {"ok": healthy, "decision": "continue" if healthy else "halt",
                "run_count": 223, "lock_count": 10,
                "findings": [] if healthy else [{"kind": "expired_lock", "severity": "halt"}]}
    return {"ok": healthy, "drift_count": 0, "orphan_count": 0 if healthy else 6,
            "launchd": {"mode": "shadow", "blocks_gate": False, "registered": 13, "installed": 39}}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("ZX_DASHBOARD_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setattr("collectors.workflow._select_managed_python", lambda root: Path("/opt/homebrew/bin/python3"))
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/scheduler-compile.py").write_text("# scheduler fixture\n")
    monkeypatch.setattr(refresh, "WORKSPACE", tmp_path)
    monkeypatch.setattr(refresh, "integrate_strategy", lambda *a: None)
    monkeypatch.setattr(refresh, "publish_strategy_artifacts", lambda *a: None)


@pytest.mark.parametrize("name,cls", [("workflow", WorkflowCollector), ("scheduler", SchedulerCollector)])
@pytest.mark.parametrize("healthy,rc", [(True, 0), (False, 1)])
def test_structured_command_diagnostics(name, cls, healthy, rc):
    obj = diagnostic(name, healthy)
    with patch(f"collectors.{name}.subprocess.run", return_value=subprocess.CompletedProcess([], rc, json.dumps(obj), "")):
        data = cls().collect()
    assert data["state"] == ("OBSERVED" if healthy else "DEGRADED")
    assert data["command_exit_code"] == rc
    for key, item in obj.items():
        assert data[key] == item


@pytest.mark.parametrize("name,cls", [("workflow", WorkflowCollector), ("scheduler", SchedulerCollector)])
@pytest.mark.parametrize("rc,body", [(1, "not JSON"), (2, "valid"), (1, "{}"), (1, "contradictory")])
def test_failed_collection_retains_cache(name, cls, rc, body):
    obj = diagnostic(name, body == "contradictory")
    raw = json.dumps(obj) if body in {"valid", "contradictory"} else body
    cached = {"state": "OBSERVED", "ok": True, "observed_at": "2026-01-01T00:00:00Z"}
    previous = {"live_sources": {name: cached}, "source_states": {name: {"status": "OK", "last_success_at": cached["observed_at"], "observed_at": cached["observed_at"], "health_semantics": "diagnostic-health/v1"}}}
    with patch(f"collectors.{name}.subprocess.run", return_value=subprocess.CompletedProcess([], rc, raw, "")):
        result = cls().run()
    assert result[1] is None and result[2]
    merged = orchestrator.RefreshOrchestrator().merge_results(previous, [result])
    assert merged["source_states"][name]["status"] == "STALE_UNAVAILABLE"
    assert merged["live_sources"][name] == cached
    assert merged["source_states"][name]["observed_at"] == cached["observed_at"]
    assert merged["source_states"][name]["last_attempt_at"]


@pytest.mark.parametrize("name,cls", [("workflow", WorkflowCollector), ("scheduler", SchedulerCollector)])
def test_timeout_rejected(name, cls):
    with patch(f"collectors.{name}.subprocess.run", side_effect=subprocess.TimeoutExpired("fixture", 1)):
        assert cls().run()[1] is None


def previous_data():
    return {"source_states": {}, "live_sources": {}, "metadata": {"source_digests": {}, "source_refs": []},
            "presentation": {}, "roadmap": {"gates": []}, "portfolio": {}, "observed_at": "2026-01-01T00:00:00Z", "runtime": {}, "documents": []}


@pytest.mark.parametrize("legacy", [False, True])
def test_health_time_is_observation_time_and_freezes_on_degraded(legacy):
    merge = (lambda p, r: refresh.apply_results(p, r, "2026-01-04T00:00:00Z")) if legacy else orchestrator.RefreshOrchestrator().merge_results
    original = previous_data()
    healthy = {"state": "OBSERVED", "ok": True, "observed_at": "2026-01-02T00:00:00Z"}
    first = merge(original, [("scheduler", healthy, None)])
    assert original == previous_data()
    assert first["source_states"]["scheduler"]["last_success_at"] == healthy["observed_at"]
    for observed in ("2026-01-03T00:00:00Z", "2026-01-05T00:00:00Z"):
        bad = {"state": "DEGRADED", "ok": False, "orphan_count": 6, "observed_at": observed}
        first = merge(first, [("scheduler", bad, None)])
        assert first["source_states"]["scheduler"]["status"] == "DEGRADED"
        assert first["source_states"]["scheduler"]["observed_at"] == observed
        assert first["source_states"]["scheduler"]["last_success_at"] == healthy["observed_at"]
        assert first["live_sources"]["scheduler"]["orphan_count"] == 6


@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("envelope,status", [({"available": False}, "UNAVAILABLE"), ({"status": "FAIL"}, "FAIL"), ({"status": "UNAVAILABLE"}, "UNAVAILABLE"), ({"ok": False}, "DEGRADED")])
def test_nonhealthy_envelopes_do_not_become_ok(legacy, envelope, status):
    merge = (lambda p, r: refresh.apply_results(p, r, "attempt")) if legacy else orchestrator.RefreshOrchestrator().merge_results
    previous = previous_data()
    previous["source_states"]["fixture"] = {"status": "OK", "last_success_at": "incorrect-history"}
    data = merge(previous, [("fixture", {**envelope, "observed_at": "observation"}, None)])
    state = data["source_states"]["fixture"]
    assert state["status"] == status
    assert state["last_success_at"] is None
    assert state["last_success_status"] == "UNKNOWN"
    assert state["observed_at"] == "observation"


@pytest.mark.parametrize("probe,name", [(refresh.probe_workflow, "workflow"), (refresh.probe_scheduler, "scheduler")])
def test_legacy_probe_accepts_only_command_specific_rc1(probe, name):
    obj = diagnostic(name)
    with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, json.dumps(obj), "")):
        data = probe()
    assert data["state"] == "DEGRADED"
    assert data["command_exit_code"] == 1
    assert data["ok"] is False
    if name == "scheduler":
        assert data["orphan_count"] == 6 and data["launchd"] == obj["launchd"]
    else:
        assert data["findings"] == obj["findings"]


def bound_fixture(tmp_path, monkeypatch):
    """Real bounded reader, real collector; only Git/meter subprocesses are fixtures."""
    import hashlib
    import sys
    import types
    from datetime import datetime, timedelta, timezone
    from runtime_paths import _ledger_bound_value_readiness
    code = tmp_path / "producer"
    ledger_root = tmp_path / "workspace"
    state = tmp_path / "dashboard-state"
    meter = code / "bin/bc-os/north_star_meter_v2.py"
    meter.parent.mkdir(parents=True); meter.write_text("# fixture meter\n")
    (code / "projects/omo").mkdir(parents=True)
    collector = code / "bin/panorama/panorama-collect.py"
    collector.parent.mkdir(parents=True); collector.write_text("# fixture collector\n")
    (ledger_root / "runtime/omo").mkdir(parents=True)
    (ledger_root / "runtime/omo/event-ledger.sqlite3").write_bytes(b"fixture ledger")
    monkeypatch.setenv("PANORAMA_CODE_ROOT", str(code))
    monkeypatch.setenv("PANORAMA_ROOT", str(ledger_root))
    monkeypatch.setitem(sys.modules, "repo_root", types.SimpleNamespace(state_root=lambda: ledger_root))
    monkeypatch.setattr(orchestrator, "STATE_ROOT", state)
    actual = {"head": "a" * 40, "dirty": False, "omo": "b" * 40}
    stamp = datetime.now(timezone.utc)
    truth = {"schema": "value-truth-snapshot/v1", "status": "not_ready", "observed_at": stamp.isoformat(),
             "truth_axes": {"personal_value": "not_ready"}, "metrics": {"total_episodes": 65, "weekly_samples": [], "verdict_distribution": {}, "gate_gaps": ["no_qualifying_episodes"]}}
    envelope = {"available": True, "event_ledger_sha256": "d" * 64, "value_truth": truth}
    def fake_command(argv, **kwargs):
        assert kwargs.get("cwd", code) == code or argv[0] == "git"
        if argv[0] == "git":
            if argv[-1] == "HEAD:projects/omo": out = actual["omo"]
            elif "rev-parse" in argv: out = actual["head"]
            else: out = " M projects/omo" if actual["dirty"] else ""
        else:
            assert str(ledger_root / "runtime/omo/event-ledger.sqlite3") in argv
            out = json.dumps(truth)
        return subprocess.CompletedProcess(argv, 0, out, "")
    monkeypatch.setattr(subprocess, "run", fake_command)
    def publish(pin="a" * 40):
        revision_id = hashlib.sha256(pin.encode()).hexdigest()
        directory = state / "revisions" / revision_id; directory.mkdir(parents=True, exist_ok=True)
        bodies = {"page": ("index.html", b"<p>fixture</p>"),
                  "data": ("data.json", json.dumps({"personal_value_truth": envelope}).encode()),
                  "agent_brief": ("agent-brief.json", json.dumps({"authority": {"value_proof_readiness": _ledger_bound_value_readiness(envelope)}}).encode())}
        artifacts = {}
        for name, (filename, body) in bodies.items():
            (directory / filename).write_bytes(body)
            artifacts[name] = {"filename": filename, "sha256": hashlib.sha256(body).hexdigest()}
        manifest = {"schema_version": "zhixing-projection-manifest/v1", "revision_id": revision_id,
                    "generated_at": stamp.isoformat(), "fresh_until": (stamp + timedelta(minutes=10)).isoformat(),
                    "producer": {"root_oid": pin, "root_tree_sha256": "e" * 64, "omo_gitlink_oid": "b" * 40,
                                 "ecos_gitlink_oid": "c" * 40, "collector_sha256": hashlib.sha256(collector.read_bytes()).hexdigest(),
                                 "value_meter_sha256": hashlib.sha256(meter.read_bytes()).hexdigest(), "process_identity": "sha256:" + "e" * 64},
                    "dashboard": {"code_oid": "d" * 40, "tree_sha256": "e" * 64, "code_bundle_sha256": "f" * 64},
                    "state_root": {"identity": "sha256:" + hashlib.sha256(str(state.resolve()).encode()).hexdigest()},
                    "contracts": {"pointer": "zhixing-projection-pointer/v1", "manifest": "zhixing-projection-manifest/v1", "reader": "zhixing-dashboard-revision-reader/v1"},
                    "source_hashes": {key: "d" * 64 for key in ("claims_store_sha256", "claims_high_water_sha256", "claims_witness_sha256", "event_ledger_sha256")},
                    "claims": {"sequence": 1, "last_receipt": "sha256:" + "e" * 64, "activation": "active", "effective_authority": "canonical", "instruction_capable": True},
                    "artifacts": artifacts}
        raw = json.dumps(manifest).encode(); (directory / "manifest.json").write_bytes(raw)
        (state / "current-revision.json").write_text(json.dumps({"schema_version": "zhixing-projection-pointer/v1", "revision_id": revision_id, "manifest_sha256": hashlib.sha256(raw).hexdigest()}))
        return directory
    directory = publish()
    return actual, publish, directory, meter, state


def test_personal_value_reloads_real_bound_pin_each_round(tmp_path, monkeypatch):
    from collectors.personal_value import PersonalValueCollector
    actual, publish, _, _, _ = bound_fixture(tmp_path, monkeypatch)
    run = lambda: orchestrator.RefreshOrchestrator._run_collector(PersonalValueCollector())
    first = run()[1]
    assert first["available"] is True and first["expected_code_revision"] == "a" * 40
    assert first["panel_value"]["state"] == "not_proven" and first["panel_value"]["samples"]["qualifying"] == 0
    actual["head"] = "c" * 40
    assert run()[1]["reason"] == "managed_code_revision_mismatch"
    publish("c" * 40)
    updated = run()[1]
    assert updated["available"] is True and updated["expected_code_revision"] == "c" * 40
    assert updated["observed_at"] == updated["value_truth"]["observed_at"]


@pytest.mark.parametrize("failure,reason", [("dirty", "managed_code_root_dirty"), ("meter", "managed_value_meter_digest_mismatch"), ("omo", "managed_omo_gitlink_mismatch"), ("manifest", "projection_manifest_hash_mismatch"), ("schema", "projection_pointer_invalid"), ("collector", "managed_collector_digest_mismatch")])
def test_personal_value_binding_guards_remain_closed(tmp_path, monkeypatch, failure, reason):
    from collectors.personal_value import PersonalValueCollector
    actual, _, directory, meter, state = bound_fixture(tmp_path, monkeypatch)
    if failure == "dirty": actual["dirty"] = True
    elif failure == "meter": meter.write_text("# dirty meter\n")
    elif failure == "omo": actual["omo"] = "e" * 40
    elif failure == "manifest": (directory / "manifest.json").write_text("{}")
    elif failure == "collector": (meter.parents[2] / "bin/panorama/panorama-collect.py").write_text("# mismatch\n")
    else: (state / "current-revision.json").write_text("{}")
    report = orchestrator.RefreshOrchestrator._run_collector(PersonalValueCollector())[1]
    assert report["available"] is False and report["reason"] == reason
    assert report["panel_value"]["state"] == "unprovable"


def test_personal_unavailable_preserves_historical_episodes_and_observation():
    cached = {"available": True, "observed_at": "2026-01-01T00:00:00Z", "value_truth": {
        "schema": "value-truth-snapshot/v1", "status": "not_ready", "observed_at": "2026-01-01T00:00:00Z",
        "truth_axes": {"personal_value": "not_ready"}, "metrics": {"total_episodes": 65, "weekly_samples": [], "gate_gaps": []}}}
    previous = {"live_sources": {"personal_value_truth": cached}, "source_states": {}}
    value = orchestrator.personal_value.unavailable_projection("old pin mismatch")
    data = orchestrator.RefreshOrchestrator().merge_results(previous, [("personal_value_truth", value, None)])
    current = data["personal_value_truth"]
    assert current["available"] is False and current["retained_value_truth"] is True
    assert current["value_truth"] == cached["value_truth"]
    assert current["observed_at"] == cached["observed_at"]
    assert current["panel_value"]["samples"]["records"] == 65
    assert current["panel_value"]["samples"]["qualifying"] == 0
    assert current["panel_value"]["state"] == "not_proven"
    assert data["source_states"]["personal_value_truth"]["status"] == "UNAVAILABLE"


def test_legacy_fresh_negative_gate_and_card_keep_observation():
    data = previous_data()
    data["runtime"]["gates"] = [{"id": "A1"}, {"id": "A4"}]
    body = {"state": "DEGRADED", "ok": False, "orphan_count": 6,
            "observed_at": "2026-01-03T00:00:00Z", "active_runs": [], "live_locks": 0, "stale_locks": 1}
    result = refresh.apply_results(data, [("scheduler", body, None), ("workflow", body, None)], "2026-01-04T00:00:00Z")
    gate = next(x for x in result["runtime"]["gates"] if x["id"] == "A4")
    card = next(x for x in result["runtime"]["runtime_cards"] if x["source"] == "workflow")
    assert gate["observed_at"] == body["observed_at"] and gate["verdict"].startswith("FAIL")
    assert card["observed_at"] == body["observed_at"] and card["status"].startswith("DEGRADED")
    assert result["source_states"]["workflow"]["last_success_at"] is None
