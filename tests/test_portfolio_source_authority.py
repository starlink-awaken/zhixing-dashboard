"""Fixed-object source proofs; fixtures never consult the host Workspace/runtime."""
import copy
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collectors.portfolio as portfolio
from collectors.base import CollectionError
import refresh
from runtime_paths import ProjectionRevisionStore, _ledger_bound_value_readiness
from strategy_projection import build_strategy

JAN1 = "2026-01-01T00:00:00+00:00"
JAN2 = "2026-01-02T00:00:00+00:00"
OID = "a" * 40


def raw_ledger(ids=("bound-1", "bound-2")):
    return ("meta: {total_bets: 999}\nbets:\n" + "".join(
        f"  - {{id: {identity}, status: {'done' if i % 2 else 'pending'}, title: 'token: fixturesecret'}}\n"
        for i, identity in enumerate(ids))).encode()


@pytest.fixture
def bound(tmp_path, monkeypatch, request):
    """Real local Git objects and the actual pointer/manifest/artifact verifier."""
    code = tmp_path / "producer"
    code.mkdir()
    def git(*args):
        return subprocess.check_output([portfolio.GIT, "-C", str(code), *args]).decode().strip()
    git("init", "-q")
    git("config", "user.email", "fixture@example.invalid")
    git("config", "user.name", "Hermetic Fixture")
    git("config", "core.autocrlf", "false")
    git("config", "core.attributesfile", "/dev/null")
    git("remote", "add", "origin", "https://github.com/starlink-awaken/omostation.git")
    path = code / portfolio.LEDGER_PATH
    path.parent.mkdir(parents=True)
    raw = raw_ledger()
    if getattr(request, "param", None) == "crlf":
        raw = raw.replace(b"\n", b"\r\n")
    path.write_bytes(raw)
    git("add", portfolio.LEDGER_PATH)
    git("commit", "-qm", "fixture baseline")
    pin = git("rev-parse", "HEAD")
    path.write_bytes(raw_ledger(("head-advance",)))
    git("add", portfolio.LEDGER_PATH)
    git("commit", "-qm", "fixture advanced head")
    path.write_bytes(raw_ledger(("dirty-1", "dirty-2", "dirty-3")))
    state = tmp_path / "dashboard-state"
    monkeypatch.setenv("PANORAMA_CODE_ROOT", str(code))
    monkeypatch.setenv("ZHIXING_DASHBOARD_STATE_ROOT", str(state))
    def publish(*, kind="raw_bytes", digest=None, observed=JAN1, expired=False, oid=None, source=None):
        stamp = datetime.now(timezone.utc) - (timedelta(minutes=30) if expired else timedelta())
        root_oid = oid or pin
        body = {"state": "OBSERVED", "sha": root_oid,
                "source": source or f"github://{portfolio.REPOSITORY}@{root_oid}/{portfolio.LEDGER_PATH}",
                "ledger_sha256": digest or hashlib.sha256(raw if kind == "raw_bytes" else raw.decode().replace("\r\n", "\n").replace("\r", "\n").strip().encode()).hexdigest(),
                "observed_at": observed, "actual": 2, "bet_records": []}
        if kind is not None:
            body["ledger_digest_kind"] = kind
        value = {"available": True, "event_ledger_sha256": "d" * 64,
                 "value_truth": {"schema": "value-truth-snapshot/v1", "status": "not_ready", "metrics": {}, "truth_axes": {}}}
        rid = "e" * 64
        directory = state / "revisions" / rid
        directory.mkdir(parents=True, exist_ok=True)
        bodies = {"page": ("index.html", b"fixture page"),
                  "data": ("data.json", json.dumps({"portfolio": body, "personal_value_truth": value}).encode()),
                  "agent_brief": ("agent-brief.json", json.dumps({"authority": {"value_proof_readiness": _ledger_bound_value_readiness(value)}}).encode())}
        artifacts = {}
        for name, (filename, content) in bodies.items():
            (directory / filename).write_bytes(content)
            artifacts[name] = {"filename": filename, "sha256": hashlib.sha256(content).hexdigest()}
        manifest = {"schema_version": "zhixing-projection-manifest/v1", "revision_id": rid,
            "generated_at": stamp.isoformat(), "fresh_until": (stamp + timedelta(minutes=10)).isoformat(),
            "producer": {"root_oid": root_oid, "root_tree_sha256": "e" * 64, "omo_gitlink_oid": "b" * 40,
                "ecos_gitlink_oid": "c" * 40, "collector_sha256": "a" * 64, "value_meter_sha256": "b" * 64,
                "process_identity": "sha256:" + "e" * 64},
            "dashboard": {"code_oid": "d" * 40, "tree_sha256": "e" * 64, "code_bundle_sha256": "f" * 64},
            "state_root": {"identity": "sha256:" + hashlib.sha256(str(state.resolve()).encode()).hexdigest()},
            "contracts": {"pointer": "zhixing-projection-pointer/v1", "manifest": "zhixing-projection-manifest/v1", "reader": "zhixing-dashboard-revision-reader/v1"},
            "source_hashes": {key: "d" * 64 for key in ("claims_store_sha256", "claims_high_water_sha256", "claims_witness_sha256", "event_ledger_sha256")},
            "claims": {"sequence": 1, "last_receipt": "sha256:" + "e" * 64, "activation": "active", "effective_authority": "canonical", "instruction_capable": True},
            "artifacts": artifacts}
        content = json.dumps(manifest).encode()
        (directory / "manifest.json").write_bytes(content)
        (state / "current-revision.json").write_text(json.dumps({"schema_version": "zhixing-projection-pointer/v1", "revision_id": rid, "manifest_sha256": hashlib.sha256(content).hexdigest()}))
        return directory
    directory = publish()
    original = portfolio._read_cmd
    calls = []
    def command(argv, **kwargs):
        calls.append(argv)
        if argv[0] == portfolio.GH:
            raise portfolio._SourceFailure(kwargs["phase"], "token: fixturesecret remote failed", rc=7)
        return original(argv, **kwargs)
    monkeypatch.setattr(portfolio, "_read_cmd", command)
    return code, raw, pin, state, publish, calls, directory


@pytest.mark.parametrize("suffix", [b"\n", b"\r\n", b"\n  \n"])
@pytest.mark.parametrize("entry", [portfolio.PortfolioCollector().collect, refresh.probe_portfolio])
def test_remote_raw_bytes_and_fixed_oid_both_shapes(monkeypatch, suffix, entry):
    raw = raw_ledger(("remote-a", "remote-b", "remote-c")).rstrip() + suffix
    if suffix == b"\r\n":
        raw = raw.replace(b"\n", b"\r\n").replace(b"\r\r\n", b"\r\n")
    calls = []
    def command(argv, **kwargs):
        calls.append((argv, kwargs))
        return (OID + "\n").encode() if "commits/main" in argv[2] else raw
    monkeypatch.setattr(portfolio, "_read_cmd", command)
    result = entry()
    assert result["state"] == "OBSERVED" and result["source_lane"] == "REMOTE_MAIN"
    assert result["sha"] == OID and f"ref={OID}" in calls[1][0][2]
    assert result["ledger_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["coverage"]["sha256"] == result["ledger_sha256"]
    assert result["actual"] == 3 and result["counts"] == {"pending": 2, "done": 1}
    assert result["declared"] == 999 and len(result["bet_records"]) == 3
    assert {"id", "title", "status", "track", "appetite", "owner", "started_at", "done_at",
            "depends_on", "depends_on_declared", "portfolio_binding", "done_when_count", "verify_count"} <= set(result["bet_records"][0])
    assert "fixturesecret" not in json.dumps(result["bet_records"])


@pytest.mark.parametrize("kind", ["raw_bytes", None])
@pytest.mark.parametrize("entry", [portfolio.PortfolioCollector().collect, refresh.probe_portfolio])
def test_bound_pin_ignores_advanced_head_dirty_file_and_publication_clock(bound, kind, entry, monkeypatch):
    code, raw, pin, state, publish, calls, _ = bound
    publish(kind=kind, expired=True)
    # The source reader may read the verified artifact bytes; never working Ledger text.
    monkeypatch.setattr(Path, "read_text", lambda *a, **k: (_ for _ in ()).throw(AssertionError("working text read")))
    result = entry()
    assert result["state"] == "PARTIAL" and result["source_lane"] == "BOUND_BASELINE"
    assert result["sha"] == pin and result["ledger_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["actual"] == 2 and [b["id"] for b in result["bet_records"]] == ["bound-1", "bound-2"]
    assert result["observed_at"] == JAN1 and result["fetched_at"] != JAN1 and result["binding_expired"] is True
    assert result["binding_digest_kind"] == ("raw_bytes" if kind else "legacy_normalized")
    assert result["remote_error"]["rc"] == 7 and "fixturesecret" not in json.dumps(result["remote_error"])
    assert any(argv[-1] == f"{pin}:{portfolio.LEDGER_PATH}" for argv in calls)
    assert not any("HEAD" in argv or "fetch" in argv for argv in calls)


@pytest.mark.parametrize("failure", ["config", "repo", "state_root", "pointer", "manifest", "artifact", "object", "oid", "digest", "algorithm", "clock"])
def test_unprovable_binding_rejected_without_head_or_working_fallback(bound, monkeypatch, failure):
    code, raw, pin, state, publish, calls, directory = bound
    if failure == "config": monkeypatch.delenv("PANORAMA_CODE_ROOT")
    elif failure == "repo": subprocess.check_call([portfolio.GIT, "-C", str(code), "remote", "set-url", "origin", "https://github.com/other/repository.git"])
    elif failure == "state_root": monkeypatch.setenv("ZHIXING_DASHBOARD_STATE_ROOT", str(state / "wrong"))
    elif failure == "pointer": (state / "current-revision.json").write_text("{}")
    elif failure == "manifest": (directory / "manifest.json").write_text("{}")
    elif failure == "artifact": (directory / "data.json").write_bytes(b"tampered")
    elif failure == "object": publish(oid="0" * 40)
    elif failure == "oid": publish(source=f"github://{portfolio.REPOSITORY}@{'f' * 40}/{portfolio.LEDGER_PATH}")
    elif failure == "digest": publish(digest="0" * 64)
    elif failure == "algorithm": publish(kind="unknown_algorithm")
    elif failure == "clock": publish(observed=None)
    name, value, error = portfolio.PortfolioCollector().run()
    assert name == "portfolio" and value is None and error
    diagnostic = json.loads(error)
    assert diagnostic["remote_error"]["rc"] == 7 and diagnostic["fallback_error"]["phase"].startswith("bound_")
    assert not any("HEAD" in argv or "fetch" in argv for argv in calls)


def previous_projection(body=None):
    body = body or {"state": "OBSERVED", "source": "github://old-object", "sha": "b" * 40,
                   "ledger_sha256": "c" * 64, "observed_at": JAN2, "actual": 1,
                   "counts": {"done": 1}, "bet_records": [{"id": "cached", "status": "done"}]}
    return {"portfolio": body, "observed_at": JAN2, "source_aliases": {"portfolio": "/portfolio"},
            "metadata": {"source_digests": {}}, "presentation": {}, "roadmap": {"gates": []},
            "source_states": {"portfolio": {"status": "OK", "last_success_at": JAN2,
                                            "health_semantics": refresh.HEALTH_SEMANTICS}},
            "live_sources": {"portfolio": body}}


def merge(chain, previous, body, error, monkeypatch):
    monkeypatch.setattr(refresh, "publish_strategy_artifacts", lambda data: None)
    if chain == "legacy":
        return refresh.apply_results(previous, [("portfolio", body, error)], "new-attempt")
    from orchestrator import RefreshOrchestrator
    return RefreshOrchestrator().merge_results(previous, [("portfolio", body, error)])


@pytest.mark.parametrize("chain", ["legacy", "orchestrator"])
def test_failed_read_retains_entire_coherent_body_and_unknown_without_cache(chain, monkeypatch):
    previous = previous_projection()
    original = copy.deepcopy(previous)
    result = merge(chain, previous, None, '{"phase":"bound_revision"}', monkeypatch)
    assert result["portfolio"] == original["portfolio"]
    assert result["live_sources"]["portfolio"] == original["portfolio"]
    assert result["source_states"]["portfolio"]["status"] == "STALE_UNAVAILABLE"
    assert result["source_states"]["portfolio"]["last_success_at"] == JAN2
    assert previous == original
    empty = {"portfolio": {}, "observed_at": JAN2, "metadata": {"source_digests": {}}, "presentation": {}, "roadmap": {"gates": []}}
    unavailable = merge(chain, empty, None, "binding unavailable", monkeypatch)
    assert unavailable["source_states"]["portfolio"]["status"] == "UNAVAILABLE"


@pytest.mark.parametrize("chain", ["legacy", "orchestrator"])
def test_partial_body_clock_follows_its_hash_through_merge_and_strategy(bound, chain, monkeypatch):
    body = portfolio.PortfolioCollector().collect()
    previous = previous_projection()
    result = merge(chain, previous, body, None, monkeypatch)
    assert result["source_states"]["portfolio"]["status"] == "PARTIAL"
    assert result["source_states"]["portfolio"]["last_success_at"] == JAN2
    strategic = build_strategy(result, {"documents": [], "records": {}, "source_states": []})
    source = next(s for s in strategic["source_states"] if s["id"] == "source:remote-portfolio")
    assert source["sha256"] == body["ledger_sha256"] and source["observed_at"] == JAN1
    assert strategic["provenance"]["remote_portfolio"]["observed_at"] == JAN1
    assert strategic["state"] == "PARTIAL"


def test_consumer_missing_content_clock_cannot_borrow_success_or_publication_time():
    snapshot = previous_projection()
    snapshot["portfolio"].pop("observed_at")
    snapshot["generated_at"] = "new-publication"
    strategic = build_strategy(snapshot, {"documents": [], "records": {}, "source_states": []})
    source = next(s for s in strategic["source_states"] if s["id"] == "source:remote-portfolio")
    assert source["observed_at"] is None and source["status"] == "UNAVAILABLE"
    assert strategic["state"] == "PARTIAL"


def test_remote_recovery_replaces_whole_identity_and_recounts(bound, monkeypatch):
    old = portfolio.PortfolioCollector().collect()
    raw = raw_ledger(("remote-recovery",))
    def command(argv, **kwargs):
        return (OID + "\n").encode() if "commits/main" in argv[2] else raw
    monkeypatch.setattr(portfolio, "_read_cmd", command)
    new = portfolio.PortfolioCollector().collect()
    assert old["sha"] != new["sha"] and new["state"] == "OBSERVED"
    assert new["actual"] == 1 and new["counts"] == {"pending": 1}
    assert new["ledger_sha256"] == hashlib.sha256(raw).hexdigest()
    assert "remote_error" not in new and new["observed_at"] != JAN1


@pytest.mark.parametrize("bound", ["crlf"], indirect=True)
def test_legacy_newline_normalization_is_proven_against_same_raw_object(bound):
    code, raw, pin, state, publish, calls, _ = bound
    publish(kind=None)
    result = portfolio.PortfolioCollector().collect()
    assert result["binding_digest_kind"] == "legacy_normalized"
    assert result["ledger_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["binding_ledger_sha256"] != result["ledger_sha256"]


@pytest.mark.parametrize("raw", [b"\xff", b"meta: {}\nbets: [", b"meta: {}\nbets: {}"])
def test_invalid_remote_content_does_not_gain_observed_identity(monkeypatch, raw):
    monkeypatch.delenv("PANORAMA_CODE_ROOT", raising=False)
    monkeypatch.setattr(portfolio, "_read_cmd", lambda argv, **kw: OID.encode() if "commits/main" in argv[2] else raw)
    with pytest.raises(CollectionError) as failure:
        portfolio.PortfolioCollector().collect()
    assert json.loads(failure.value.reason)["remote_error"]["phase"] == "remote_ledger_blob"


def test_streaming_limit_accepts_boundary_then_stops_oversized_child():
    for count in (4096, 4097):
        argv = [sys.executable, "-B", "-c", f"import os; os.write(1,b'x'*{count})"]
        if count == 4096:
            assert len(portfolio._read_cmd(argv, phase="fixture", deadline=time.monotonic()+2, timeout=2, maximum=4096)) == count
        else:
            with pytest.raises(portfolio._SourceFailure, match="byte budget"):
                portfolio._read_cmd(argv, phase="fixture", deadline=time.monotonic()+2, timeout=2, maximum=4096)


def test_streaming_deadline_is_cumulative_and_kills_timeout():
    argv = [sys.executable, "-B", "-c", "import time;time.sleep(2)"]
    begin = time.monotonic()
    with pytest.raises(portfolio._SourceFailure) as failure:
        portfolio._read_cmd(argv, phase="fixture", deadline=begin+0.05, timeout=20, maximum=4096)
    assert failure.value.diagnostic["timeout"] is True and time.monotonic()-begin < 1
    assert portfolio.SOURCE_DEADLINE_SECONDS < portfolio.PortfolioCollector.timeout


def test_structured_legacy_probe_error_survives_bounded_entry(monkeypatch):
    reason = json.dumps({"remote_error": {"phase": "remote_main_oid", "rc": 7}, "fallback_error": {"phase": "bound_revision"}})
    monkeypatch.setattr(refresh, "run_cmd", lambda *a, **k: {"_portfolio_collection_error": reason})
    assert refresh.bounded_probe("portfolio") == ("portfolio", None, reason)
