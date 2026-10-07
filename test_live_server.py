"""Contract tests use only temporary logs and an ephemeral loopback listener."""
import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import runtime_paths

MODULE_PATH = Path(__file__).with_name("live_server.py")


class LiveServerContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not MODULE_PATH.exists():
            return
        spec = importlib.util.spec_from_file_location("dashboard_live_server", MODULE_PATH)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def setUp(self):
        self.assertTrue(MODULE_PATH.exists(), "The bounded read-only server is not implemented")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.log = self.root / "events.jsonl"
        self.page = self.root / "index.html"
        self.page.write_text("<!doctype html><title>Local dashboard</title>", encoding="utf-8")
        self.documents_root = self.root / "documents"
        self.documents_root.mkdir()
        self.registry = self.root / "current.json"
        self.registry.write_text('{"documents": []}', encoding="utf-8")

    def write_events(self, *events):
        self.log.write_text("".join(json.dumps(x) + "\n" for x in events), encoding="utf-8")

    def collect(self, **kwargs):
        return self.mod.collect_logs({"test": self.log}, **kwargs)

    def test_whitelist_hides_messages_credentials_and_nested_payloads(self):
        self.write_events({"timestamp": "2026-09-08T01:00:00Z", "event": "claimed",
                           "agent_id": "agent-one", "run_id": "run-1", "status": "active",
                           "message": "PRIVATE MESSAGE", "prompt": "PRIVATE PROMPT",
                           "token": "sk-secret", "payload": {"output": "PRIVATE OUTPUT"}})
        result = self.collect()
        body = json.dumps(result)
        for hidden in ["PRIVATE", "sk-secret", "payload", "prompt"]:
            self.assertNotIn(hidden, body)
        event = result["events"][0]
        self.assertEqual(event["agent"], "agent-one")
        self.assertEqual(event["run"], "run-1")
        self.assertEqual(event["event"], "claimed")
        self.assertEqual(result["sources"][0]["status"], "AVAILABLE")
        self.assertTrue(result["read_only"])

    def test_malicious_metadata_is_not_echoed(self):
        self.write_events({"timestamp": "bad time with SECRET", "event": "<script>alert(1)</script>",
                           "actor": "ghp_abcdefghijklmnopqrstuvwxyz0123456789",
                           "run": "/Users/secret-user/project", "status": "Bearer abcdef"})
        body = json.dumps(self.collect())
        for hidden in ["script", "secret-user", "ghp_", "Bearer", "SECRET"]:
            self.assertNotIn(hidden, body)

    def test_event_ids_remain_stable_across_append_and_limit_is_respected(self):
        self.write_events({"ts": "2026-09-08T01:00:00Z", "type": "first"})
        first_id = self.collect()["events"][0]["id"]
        with self.log.open("a") as stream:
            stream.write(json.dumps({"ts": "2026-09-08T01:00:01Z", "type": "second"}) + "\n")
        result = self.collect()
        self.assertEqual([x["event"] for x in result["events"]], ["second", "first"])
        self.assertEqual(result["events"][1]["id"], first_id)
        self.assertEqual(len(self.collect(limit=1)["events"]), 1)

    def test_missing_source_is_unavailable_not_empty_success(self):
        result = self.collect()
        self.assertEqual(result["events"], [])
        self.assertEqual(result["sources"][0]["status"], "UNAVAILABLE")
        self.assertEqual(result["sources"][0]["reason"], "missing")

    def test_bounded_tail_reports_bad_and_oversized_lines(self):
        self.log.write_bytes(b"x" * 1100000 + b"\n" + b"x" * 17000 + b"\nnot-json\n" +
                             json.dumps({"type": "latest"}).encode() + b"\n")
        result = self.collect()
        source = result["sources"][0]
        self.assertLessEqual(source["bytes_read"], 1048576)
        self.assertTrue(source["tail_truncated"])
        self.assertEqual(source["oversized_lines"], 1)
        self.assertEqual(source["malformed_lines"], 1)
        self.assertEqual(result["events"][0]["event"], "latest")
        self.assertEqual(source["sha256_scope"], "bounded_tail_bytes")
        self.assertEqual(len(source["sha256"]), 64)

    def test_symlink_source_is_rejected(self):
        real = self.root / "real.jsonl"
        real.write_text('{"event":"should-not-read"}\n', encoding="utf-8")
        self.log.symlink_to(real)
        result = self.collect()
        self.assertEqual(result["events"], [])
        self.assertEqual(result["sources"][0]["status"], "UNAVAILABLE")

    def test_mesh_and_refresh_time_keys_are_observed_as_event_times(self):
        self.write_events({"occurred_at": "2026-09-08T01:00:01Z", "event_type": "mesh_health"},
                           {"published_at": "2026-09-08T01:00:02Z", "attempted_at": "2026-09-08T01:00:00Z"})
        result = self.collect()
        self.assertEqual(result["events"][0]["timestamp"], "2026-09-08T01:00:02.000000Z")
        self.assertEqual(result["events"][1]["timestamp"], "2026-09-08T01:00:01.000000Z")

    def start_server(self):
        self.write_events({"ts": "2026-09-08T01:00:00Z", "event": "test-event"})
        server = self.mod.make_server(port=0, page_path=self.page, sources={"test": self.log},
                                      snapshot_path=self.registry, document_root=self.documents_root)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.origin = "http://127.0.0.1:" + str(server.server_port)
        return server

    def test_dashboard_code_identity_hashes_the_full_clean_git_tree(self):
        code_root = self.root / "dashboard-code"
        code_root.mkdir()
        for name in ("live_server.py", "observatory_query.py", "runtime_paths.py"):
            (code_root / name).write_bytes((Path(self.mod.__file__).parent / name).read_bytes())
        (code_root / "tracked-static.txt").write_text("bound\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", code_root], check=True)
        subprocess.run(["git", "-C", code_root, "config", "user.email", "test@example.invalid"], check=True)
        subprocess.run(["git", "-C", code_root, "config", "user.name", "test"], check=True)
        subprocess.run(["git", "-C", code_root, "add", "."], check=True)
        subprocess.run(["git", "-C", code_root, "commit", "-qm", "fixture"], check=True)

        identity = self.mod.resolve_dashboard_code_identity(code_root)
        tree_listing = subprocess.run(
            ["git", "-C", code_root, "ls-tree", "-r", "--full-tree", "HEAD"],
            check=True,
            capture_output=True,
        ).stdout
        self.assertEqual(identity["tree_sha256"], hashlib.sha256(tree_listing).hexdigest())
        self.assertEqual(identity["code_bundle_sha256"], self.mod.CODE_BUNDLE_SHA256)

        probe = self.mod.probe_dashboard_code_identity(code_root)
        self.assertEqual(probe["code_oid"], identity["code_oid"])

        (code_root / "untracked.txt").write_text("drift\n", encoding="utf-8")
        with self.assertRaisesRegex(self.mod.ProjectionStateError, "CODE_DRIFT"):
            self.mod.probe_dashboard_code_identity(code_root)

        (code_root / "tracked-static.txt").write_text("drift\n", encoding="utf-8")
        with self.assertRaisesRegex(self.mod.ProjectionStateError, "CODE_DRIFT"):
            self.mod.resolve_dashboard_code_identity(code_root)

    def test_code_identity_cache_hits_for_same_revision_and_clean_probe(self):
        calls = 0

        def resolver():
            nonlocal calls
            calls += 1
            return {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            }

        cache = self.mod.DashboardCodeIdentityCache(
            resolver=resolver,
            probe=lambda: {"code_oid": "b" * 40},
        )
        binding = ("revision-a", "pointer-a", "manifest-a", "b" * 40)

        first = cache.resolve(binding)
        second = cache.resolve(binding)

        self.assertEqual(first, second)
        self.assertEqual(calls, 1)

    def test_code_identity_cache_invalidates_for_control_or_head_change(self):
        calls = 0
        probe_oid = "b" * 40

        def resolver():
            nonlocal calls
            calls += 1
            return {
                "code_oid": probe_oid,
                "tree_sha256": str(calls) * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            }

        cache = self.mod.DashboardCodeIdentityCache(
            resolver=resolver,
            probe=lambda: {"code_oid": probe_oid},
        )
        binding_a = ("revision-a", "pointer-a", "manifest-a", "b" * 40)
        binding_b = ("revision-a", "pointer-b", "manifest-a", "b" * 40)
        cache.resolve(binding_a)
        cache.resolve(binding_b)
        probe_oid = "c" * 40
        binding_c = ("revision-c", "pointer-c", "manifest-c", "c" * 40)
        identity = cache.resolve(binding_c)

        self.assertEqual(calls, 3)
        self.assertEqual(identity["code_oid"], "c" * 40)

    def test_code_identity_cache_discards_success_after_any_error(self):
        calls = 0
        probe_error = None
        resolver_error = False

        def resolver():
            nonlocal calls, resolver_error
            calls += 1
            if resolver_error:
                raise subprocess.TimeoutExpired("git", 10)
            return {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            }

        def probe():
            if probe_error is not None:
                raise probe_error
            return {"code_oid": "b" * 40}

        cache = self.mod.DashboardCodeIdentityCache(resolver=resolver, probe=probe)
        binding = ("revision-a", "pointer-a", "manifest-a", "b" * 40)
        cache.resolve(binding)
        probe_error = self.mod.ProjectionStateError(
            "IDENTITY_UNBOUND", "projection_identity_unbound"
        )
        with self.assertRaisesRegex(self.mod.ProjectionStateError, "IDENTITY_UNBOUND"):
            cache.resolve(binding)
        probe_error = None
        cache.resolve(binding)
        resolver_error = True
        with self.assertRaises(subprocess.TimeoutExpired):
            cache.resolve(("revision-b", "pointer-b", "manifest-b", "b" * 40))
        resolver_error = False
        cache.resolve(binding)

        self.assertEqual(calls, 4)

    def test_code_identity_cache_single_flights_concurrent_first_load(self):
        calls = 0
        start = threading.Barrier(8)

        def resolver():
            nonlocal calls
            calls += 1
            time.sleep(0.05)
            return {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            }

        cache = self.mod.DashboardCodeIdentityCache(
            resolver=resolver,
            probe=lambda: {"code_oid": "b" * 40},
        )
        binding = ("revision-a", "pointer-a", "manifest-a", "b" * 40)

        def worker(_):
            start.wait(timeout=1)
            return cache.resolve(binding)

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(worker, range(8)))

        self.assertEqual(len(results), 8)
        self.assertEqual(calls, 1)

    def test_code_identity_probe_timeout_fails_closed(self):
        original_run = self.mod.subprocess.run

        def timeout(*args, **kwargs):
            raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout"))

        self.mod.subprocess.run = timeout
        self.addCleanup(setattr, self.mod.subprocess, "run", original_run)

        with self.assertRaisesRegex(self.mod.ProjectionStateError, "IDENTITY_UNBOUND"):
            self.mod.probe_dashboard_code_identity(self.root)

    def test_projection_identity_binding_changes_when_controls_are_rewritten(self):
        state_root, _ = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        revision = store.load()
        original = self.mod.projection_code_identity_binding(store, revision)

        pointer_body = store.pointer_path.read_bytes()
        store.pointer_path.write_bytes(pointer_body)
        pointer_changed = self.mod.projection_code_identity_binding(store, revision)

        manifest_body = revision.manifest_path.read_bytes()
        revision.manifest_path.write_bytes(manifest_body)
        manifest_changed = self.mod.projection_code_identity_binding(store, revision)

        self.assertNotEqual(original, pointer_changed)
        self.assertNotEqual(pointer_changed, manifest_changed)

    def test_projection_lease_is_reloaded_while_identity_cache_hits(self):
        state_root, _ = self.write_projection_revision()
        server = self.start_projection_server(state_root)
        original_load = server.projection_store.load
        lease_loads = 0
        identity_loads = 0
        probes = 0

        def load(*, require_fresh=True):
            nonlocal lease_loads
            lease_loads += 1
            return original_load(require_fresh=require_fresh)

        def resolver():
            nonlocal identity_loads
            identity_loads += 1
            return {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            }

        def probe():
            nonlocal probes
            probes += 1
            return {"code_oid": "b" * 40}

        server.projection_store.load = load
        server.dashboard_identity_cache = self.mod.DashboardCodeIdentityCache(
            resolver=resolver,
            probe=probe,
        )
        server.projection_revision()
        server.projection_revision()

        self.assertEqual(lease_loads, 2)
        self.assertEqual(probes, 2)
        self.assertEqual(identity_loads, 1)

    def test_projection_store_reuses_unchanged_artifact_bodies_without_rehash_or_reparse(self):
        state_root, revision_root = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        artifact_bodies = {
            (revision_root / filename).read_bytes()
            for filename in ("index.html", "data.json", "agent-brief.json")
        }
        artifact_reads = 0
        artifact_hashes = 0
        artifact_json_parses = 0
        original_read = runtime_paths._read_regular
        original_hash = runtime_paths.hashlib.sha256
        original_loads = runtime_paths.json.loads

        def read(path, **kwargs):
            nonlocal artifact_reads
            if Path(path).name in {"index.html", "data.json", "agent-brief.json"}:
                artifact_reads += 1
            return original_read(path, **kwargs)

        def sha256(body=b""):
            nonlocal artifact_hashes
            if body in artifact_bodies:
                artifact_hashes += 1
            return original_hash(body)

        def loads(value, *args, **kwargs):
            nonlocal artifact_json_parses
            if value in artifact_bodies:
                artifact_json_parses += 1
            return original_loads(value, *args, **kwargs)

        runtime_paths._read_regular = read
        runtime_paths.hashlib.sha256 = sha256
        runtime_paths.json.loads = loads
        try:
            first = store.load()
            second = store.load()
        finally:
            runtime_paths._read_regular = original_read
            runtime_paths.hashlib.sha256 = original_hash
            runtime_paths.json.loads = original_loads

        self.assertEqual(first.revision_id, second.revision_id)
        self.assertEqual(artifact_reads, 3)
        self.assertEqual(artifact_hashes, 3)
        self.assertEqual(artifact_json_parses, 2)

    def test_projection_store_invalidates_same_size_mutation_with_restored_mtime(self):
        state_root, revision_root = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        store.load()
        page_path = revision_root / "index.html"
        original = page_path.read_bytes()
        original_stat = page_path.stat()
        page_path.write_bytes(original.replace(b"revision", b"tampered", 1))
        os.utime(page_path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))

        with self.assertRaisesRegex(self.mod.ProjectionStateError, "ARTIFACT_HASH_MISMATCH"):
            store.load()

        self.assertIsNone(store._artifact_cache)

    def test_projection_store_invalidates_inode_replacement_and_revalidates_all_artifacts(self):
        state_root, revision_root = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        store.load()
        page_path = revision_root / "index.html"
        replacement = revision_root / "replacement.html"
        replacement.write_bytes(page_path.read_bytes())
        original_read = runtime_paths._read_regular
        artifact_reads = 0

        def read(path, **kwargs):
            nonlocal artifact_reads
            if Path(path).name in {"index.html", "data.json", "agent-brief.json"}:
                artifact_reads += 1
            return original_read(path, **kwargs)

        runtime_paths._read_regular = read
        try:
            os.replace(replacement, page_path)
            revision = store.load()
        finally:
            runtime_paths._read_regular = original_read

        self.assertEqual(revision.revision_id, "a" * 64)
        self.assertEqual(artifact_reads, 3)

    def test_projection_store_pointer_switch_discards_prior_artifact_cache(self):
        state_root, _ = self.write_projection_revision(
            revision_id="a" * 64, data={"generation_id": "first"}
        )
        store = self.mod.ProjectionRevisionStore(state_root)
        self.assertEqual(json.loads(store.load().artifact_bodies["data"])["generation_id"], "first")

        self.write_projection_revision(
            revision_id="e" * 64, data={"generation_id": "second"}
        )
        revision = store.load()

        self.assertEqual(revision.revision_id, "e" * 64)
        self.assertEqual(json.loads(revision.artifact_bodies["data"])["generation_id"], "second")

    def test_projection_store_checks_expiry_on_cached_artifact_hit(self):
        now = datetime.now(timezone.utc)
        state_root, _ = self.write_projection_revision(
            generated_at=(now - timedelta(minutes=2)).isoformat().replace("+00:00", "Z"),
            fresh_until=(now - timedelta(minutes=1)).isoformat().replace("+00:00", "Z"),
        )
        store = self.mod.ProjectionRevisionStore(state_root)
        store.load(require_fresh=False)

        with self.assertRaisesRegex(self.mod.ProjectionStateError, "STALE"):
            store.load(require_fresh=True)

        self.assertIsNone(store._artifact_cache)

    def test_projection_store_single_flights_concurrent_first_artifact_load(self):
        state_root, _ = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        barrier = threading.Barrier(8)
        artifact_reads = 0
        original_read = runtime_paths._read_regular

        def read(path, **kwargs):
            nonlocal artifact_reads
            if Path(path).name in {"index.html", "data.json", "agent-brief.json"}:
                artifact_reads += 1
                time.sleep(0.02)
            return original_read(path, **kwargs)

        def load(_):
            barrier.wait(timeout=2)
            return store.load().revision_id

        runtime_paths._read_regular = read
        try:
            with ThreadPoolExecutor(max_workers=8) as pool:
                revisions = list(pool.map(load, range(8)))
        finally:
            runtime_paths._read_regular = original_read

        self.assertEqual(revisions, ["a" * 64] * 8)
        self.assertEqual(artifact_reads, 3)

    def test_projection_store_malformed_artifact_fails_closed_and_clears_cache(self):
        state_root, revision_root = self.write_projection_revision()
        store = self.mod.ProjectionRevisionStore(state_root)
        store.load()
        malformed = b"{not-json}"
        data_path = revision_root / "data.json"
        data_path.write_bytes(malformed)
        manifest_path = revision_root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["artifacts"]["data"]["sha256"] = hashlib.sha256(malformed).hexdigest()
        manifest_body = json.dumps(manifest, sort_keys=True).encode()
        manifest_path.write_bytes(manifest_body)
        pointer_path = state_root / "current-revision.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        pointer["manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest()
        pointer_path.write_text(json.dumps(pointer), encoding="utf-8")

        with self.assertRaisesRegex(self.mod.ProjectionStateError, "ARTIFACT_INVALID"):
            store.load()

        self.assertIsNone(store._artifact_cache)

    def write_projection_revision(
        self,
        *,
        revision_id="a" * 64,
        data=None,
        brief=None,
        generated_at=None,
        fresh_until=None,
    ):
        now = datetime.now(timezone.utc)
        generated_at = generated_at or now.isoformat().replace("+00:00", "Z")
        fresh_until = fresh_until or (now + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
        state_root = self.root / "projection-state"
        revision_root = state_root / "revisions" / revision_id
        revision_root.mkdir(parents=True, exist_ok=True)
        data_payload = dict(data or {"generation_id": revision_id})
        data_payload.setdefault(
            "recent_events",
            {
                "events": [{"ts": "2026-09-08T01:00:00Z", "event": "bound-event", "source": "test"}],
                "events_all": [{"ts": "2026-09-08T01:00:00Z", "event": "bound-event", "source": "test"}],
                "sources": [{"name": "test", "window_count": 1, "total_count": 1}],
            },
        )
        data_payload.setdefault(
            "personal_value_truth",
            {
                "available": True,
                "event_ledger_sha256": "4" * 64,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {"total_episodes": 0, "weekly_samples": []},
                },
            },
        )
        brief_payload = dict(
            brief or {"generated_at": "2026-09-23T23:00:00Z"}
        )
        brief_authority = dict(
            brief_payload.get("authority")
            if isinstance(brief_payload.get("authority"), dict)
            else {}
        )
        brief_authority.setdefault(
            "value_proof_readiness",
            {
                "schema": "ledger-bound-value-proof-readiness/v1",
                "status": "NOT_PROVEN",
                "available": True,
                "source": "value-truth-snapshot/v1",
                "event_ledger_sha256": "4" * 64,
                "samples_total": 0,
                "qualifying_samples": 0,
                "target_samples": 30,
                "remaining_samples": 30,
                "qualifying_weeks": 0,
                "target_weeks": 4,
                "legacy_metrics_excluded": True,
            },
        )
        brief_payload["authority"] = brief_authority
        artifacts = {
            "page": ("index.html", b"<!doctype html><title>revision page</title>"),
            "data": (
                "data.json",
                json.dumps(data_payload).encode(),
            ),
            "agent_brief": (
                "agent-brief.json",
                json.dumps(brief_payload).encode(),
            ),
        }
        manifest_artifacts = {}
        for name, (filename, body) in artifacts.items():
            (revision_root / filename).write_bytes(body)
            manifest_artifacts[name] = {
                "filename": filename,
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        manifest = {
            "schema_version": "zhixing-projection-manifest/v1",
            "revision_id": revision_id,
            "generated_at": generated_at,
            "fresh_until": fresh_until,
            "producer": {
                "root_oid": "c" * 40,
                "root_tree_sha256": "8" * 64,
                "omo_gitlink_oid": "e" * 40,
                "ecos_gitlink_oid": "a" * 40,
                "collector_sha256": "d" * 64,
                "value_meter_sha256": "9" * 64,
                "process_identity": "sha256:" + "f" * 64,
            },
            "dashboard": {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            },
            "state_root": {
                "identity": "sha256:" + hashlib.sha256(
                    str(state_root.resolve()).encode("utf-8")
                ).hexdigest(),
            },
            "contracts": {
                "pointer": "zhixing-projection-pointer/v1",
                "manifest": "zhixing-projection-manifest/v1",
                "reader": "zhixing-dashboard-revision-reader/v1",
            },
            "source_hashes": {
                "claims_store_sha256": "1" * 64,
                "claims_high_water_sha256": "2" * 64,
                "claims_witness_sha256": "3" * 64,
                "event_ledger_sha256": "4" * 64,
            },
            "claims": {
                "sequence": 2,
                "last_receipt": "sha256:" + "5" * 64,
                "activation": "shadow-active",
                "effective_authority": "v1",
                "instruction_capable": False,
            },
            "artifacts": manifest_artifacts,
        }
        manifest_body = json.dumps(manifest, sort_keys=True).encode()
        (revision_root / "manifest.json").write_bytes(manifest_body)
        pointer = {
            "schema_version": "zhixing-projection-pointer/v1",
            "revision_id": revision_id,
            "manifest_sha256": hashlib.sha256(manifest_body).hexdigest(),
        }
        (state_root / "current-revision.json").write_text(
            json.dumps(pointer), encoding="utf-8"
        )
        return state_root, revision_root

    def start_projection_server(
        self,
        state_root,
        *,
        bind_code_identity=True,
        dashboard_code_oid=None,
        dashboard_code_sha256=None,
    ):
        self.write_events({"ts": "2026-09-08T01:00:00Z", "event": "test-event"})
        server = self.mod.make_server(
            port=0,
            projection_state_root=state_root,
            dashboard_code_oid=(
                dashboard_code_oid
                if dashboard_code_oid is not None
                else ("b" * 40 if bind_code_identity else "")
            ),
            dashboard_code_sha256=(
                dashboard_code_sha256
                if dashboard_code_sha256 is not None
                else (self.mod.CODE_BUNDLE_SHA256 if bind_code_identity else "")
            ),
            dashboard_tree_sha256=("6" * 64 if bind_code_identity else ""),
            sources={"test": self.log},
            document_root=self.documents_root,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.origin = "http://127.0.0.1:" + str(server.server_port)
        return server

    def request(self, path, headers=None, method="GET"):
        request = Request(self.origin + path, headers=headers or {}, method=method)
        try:
            with urlopen(request, timeout=2) as response:
                return response.status, response.headers, response.read()
        except HTTPError as response:
            with response:
                return response.code, response.headers, response.read()

    def test_server_binds_loopback_and_serves_fixed_page_health_and_logs(self):
        server = self.start_server()
        self.assertEqual(server.server_address[0], "127.0.0.1")
        code, _, body = self.request("/")
        self.assertEqual(code, 200)
        self.assertEqual(body, self.page.read_bytes())
        code, _, body = self.request("/health")
        self.assertEqual(code, 200)
        health = json.loads(body)
        self.assertFalse(health["read_only"])
        self.assertEqual(health["service"], "zhixing-dashboard-live")
        code, headers, body = self.request("/api/logs?source=test&limit=1", {"Origin": self.origin})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["events"][0]["event"], "test-event")
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(headers["Cache-Control"], "no-store")

    def test_projection_routes_and_health_share_one_bound_revision(self):
        state_root, _ = self.write_projection_revision(
            data={"generation_id": "bound-generation", "panel_value": {"state": "not_proven"}},
            brief={
                "generated_at": "2026-09-23T23:00:00Z",
                "authority": {"binding": "bound"},
            },
        )
        self.start_projection_server(state_root)

        self.assertIn(b"revision page", self.request("/")[2])
        self.assertEqual(json.loads(self.request("/data.json")[2])["generation_id"], "bound-generation")
        self.assertEqual(
            json.loads(self.request("/api/logs?source=test&limit=1")[2])["events"][0]["event"],
            "bound-event",
        )
        brief = json.loads(self.request("/agent-brief.json")[2])
        self.assertEqual(brief["authority"]["binding"], "bound")
        self.assertEqual(
            brief["authority"]["value_proof_readiness"]["event_ledger_sha256"],
            "4" * 64,
        )
        health = json.loads(self.request("/health")[2])
        self.assertTrue(health["read_only"])
        self.assertEqual(health["projection_status"], "BOUND_FRESH")
        self.assertEqual(health["state_revision"], "a" * 64)
        self.assertEqual(health["producer_root_oid"], "c" * 40)
        self.assertEqual(health["producer_omo_gitlink_oid"], "e" * 40)
        self.assertEqual(health["producer_ecos_gitlink_oid"], "a" * 40)
        self.assertEqual(health["claims_sequence"], 2)
        self.assertEqual(health["claims_last_receipt"], "sha256:" + "5" * 64)
        self.assertFalse(health["claims_instruction_capable"])
        self.assertEqual(health["dashboard_code_oid"], "b" * 40)
        self.assertFalse(health["code_drift"])

    def test_projection_mode_rejects_every_post_operation(self):
        state_root, _ = self.write_projection_revision()
        self.start_projection_server(state_root)

        for operation in (
            "copilot/ask",
            "proposals/submit",
            "proposals/adjudicate",
            "health/auto-heal",
            "health/execute-heal",
            "bos/invoke",
            "loops/step",
        ):
            with self.subTest(operation=operation):
                status, _, body = self.request(
                    "/api/v1/" + operation,
                    {"Origin": self.origin, "Content-Type": "application/json"},
                    method="POST",
                )
                self.assertEqual(status, 405)
                self.assertEqual(json.loads(body)["error"], "read_only_get_only")

    def test_unbound_code_identity_is_visible_as_drift(self):
        state_root, _ = self.write_projection_revision()
        self.start_projection_server(state_root, bind_code_identity=False)

        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "IDENTITY_UNBOUND")
        self.assertIsNone(health["dashboard_code_oid"])
        self.assertTrue(health["code_drift"])

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_identity_unbound")

    def test_invalid_code_identity_is_not_echoed_by_health(self):
        state_root, _ = self.write_projection_revision()
        self.start_projection_server(
            state_root,
            dashboard_code_oid="not-an-oid-secret",
            dashboard_code_sha256="sk-sensitive-environment-value",
        )

        body = self.request("/health")[2]
        health = json.loads(body)
        self.assertIsNone(health["dashboard_code_oid"])
        self.assertIsNone(health["expected_dashboard_code_sha256"])
        self.assertTrue(health["code_drift"])
        self.assertNotIn(b"sensitive-environment-value", body)

    def test_manifest_requires_dashboard_code_binding(self):
        state_root, revision_root = self.write_projection_revision()
        manifest_path = revision_root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        del manifest["dashboard"]
        manifest_body = json.dumps(manifest, sort_keys=True).encode()
        manifest_path.write_bytes(manifest_body)
        pointer_path = state_root / "current-revision.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        pointer["manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest()
        pointer_path.write_text(json.dumps(pointer), encoding="utf-8")
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_manifest_invalid")

    def test_dashboard_code_oid_mismatch_fails_closed(self):
        state_root, _ = self.write_projection_revision()
        self.start_projection_server(state_root, dashboard_code_oid="f" * 40)

        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "CODE_DRIFT")
        self.assertTrue(health["code_drift"])
        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_code_drift")

    def test_missing_projection_pointer_fails_closed(self):
        state_root = self.root / "empty-projection-state"
        state_root.mkdir()
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_pointer_unavailable")
        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "POINTER_UNAVAILABLE")
        self.assertTrue(health["code_drift"])

    def test_event_stream_reports_and_follows_bound_revision_without_fake_metrics(self):
        state_root, _ = self.write_projection_revision(
            revision_id="a" * 64,
            data={"generation_id": "first"},
        )
        self.start_projection_server(state_root)

        with urlopen(self.origin + "/events/stream", timeout=12) as response:
            self.assertEqual(response.readline().decode().strip(), "event: connected")
            initial = json.loads(response.readline().decode().removeprefix("data: "))
            self.assertEqual(initial["state_revision"], "a" * 64)
            self.assertEqual(initial["generation_id"], "first")
            self.assertNotIn("vram_usage", initial)
            self.assertNotIn("active_loops", initial)

            self.write_projection_revision(
                revision_id="e" * 64,
                data={"generation_id": "second"},
            )
            response.readline()
            self.assertEqual(response.readline().decode().strip(), "event: snapshot_updated")
            updated = json.loads(response.readline().decode().removeprefix("data: "))
            self.assertEqual(updated["state_revision"], "e" * 64)
            self.assertEqual(updated["generation_id"], "second")
            response.readline()
            self.assertEqual(response.readline().decode().strip(), "event: pulse")
            first_pulse = json.loads(
                response.readline().decode().removeprefix("data: ")
            )
            self.assertEqual(first_pulse["cycle"], 1)
            response.readline()
            self.assertEqual(response.readline().decode().strip(), "event: pulse")
            second_pulse = json.loads(
                response.readline().decode().removeprefix("data: ")
            )
            self.assertEqual(second_pulse["cycle"], 2)

    def test_event_stream_reports_stale_after_revision_revalidation_fails(self):
        state_root, _ = self.write_projection_revision(data={"generation_id": "first"})
        server = self.start_projection_server(state_root)
        original_revision = server.projection_revision()
        calls = 0

        def stale_after_initial_binding():
            nonlocal calls
            calls += 1
            if calls == 1:
                return original_revision
            raise self.mod.ProjectionStateError("STALE", "projection_stale")

        server.projection_revision = stale_after_initial_binding

        with urlopen(self.origin + "/events/stream", timeout=7) as response:
            self.assertEqual(response.readline().decode().strip(), "event: connected")
            response.readline()
            response.readline()
            self.assertEqual(response.readline().decode().strip(), "event: pulse")
            pulse = json.loads(response.readline().decode().removeprefix("data: "))
            self.assertEqual(pulse["status"], "STALE")
            self.assertEqual(pulse["error"], "projection_stale")

    def test_pointer_switch_is_observed_without_restart(self):
        state_root, _ = self.write_projection_revision(
            revision_id="a" * 64,
            data={"generation_id": "first"},
        )
        self.start_projection_server(state_root)
        self.assertEqual(json.loads(self.request("/data.json")[2])["generation_id"], "first")

        self.write_projection_revision(
            revision_id="e" * 64,
            data={"generation_id": "second"},
        )
        self.assertEqual(json.loads(self.request("/data.json")[2])["generation_id"], "second")
        self.assertEqual(json.loads(self.request("/health")[2])["state_revision"], "e" * 64)

    def test_one_request_never_validates_one_revision_and_serves_another(self):
        state_root, _ = self.write_projection_revision(
            revision_id="a" * 64,
            data={"generation_id": "first"},
        )
        server = self.start_projection_server(state_root)
        original_load = server.projection_store.load
        calls = 0

        def switch_pointer_after_first_load(*, require_fresh=True):
            nonlocal calls
            revision = original_load(require_fresh=require_fresh)
            calls += 1
            if calls == 1:
                self.write_projection_revision(
                    revision_id="e" * 64,
                    data={"generation_id": "second"},
                )
            return revision

        server.projection_store.load = switch_pointer_after_first_load

        status, _, body = self.request("/data.json")

        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["generation_id"], "first")
        self.assertEqual(calls, 1)

    def test_request_serves_the_exact_bytes_validated_before_path_replacement(self):
        state_root, revision_root = self.write_projection_revision(
            revision_id="a" * 64,
            data={"generation_id": "validated"},
        )
        server = self.start_projection_server(state_root)
        original_load = server.projection_store.load
        calls = 0

        def replace_artifact_after_first_load(*, require_fresh=True):
            nonlocal calls
            revision = original_load(require_fresh=require_fresh)
            calls += 1
            if calls == 1:
                (revision_root / "data.json").write_text(
                    json.dumps({"generation_id": "replaced"}), encoding="utf-8"
                )
            return revision

        server.projection_store.load = replace_artifact_after_first_load

        status, _, body = self.request("/data.json")

        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["generation_id"], "validated")
        self.assertEqual(calls, 1)

    def test_tampered_artifact_fails_closed_and_health_names_reason(self):
        state_root, revision_root = self.write_projection_revision()
        (revision_root / "data.json").write_text('{"tampered": true}', encoding="utf-8")
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_artifact_hash_mismatch")
        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "ARTIFACT_HASH_MISMATCH")

    def test_value_truth_must_match_manifest_event_ledger_digest(self):
        state_root, _ = self.write_projection_revision(data={
            "generation_id": "mismatched-value-ledger",
            "personal_value_truth": {
                "available": True,
                "event_ledger_sha256": "9" * 64,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                },
            },
        })
        self.start_projection_server(state_root)

        status, _, body = self.request("/api/v1/value/metrics")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_source_drift")
        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "SOURCE_DRIFT")
        self.assertTrue(health["code_drift"])

    def test_agent_brief_value_readiness_must_equal_data_truth(self):
        contradictory = {
            "schema": "ledger-bound-value-proof-readiness/v1",
            "status": "PROVEN",
            "available": True,
            "source": "value-truth-snapshot/v1",
            "event_ledger_sha256": "4" * 64,
            "samples_total": 30,
            "qualifying_samples": 30,
            "target_samples": 30,
            "remaining_samples": 0,
            "qualifying_weeks": 4,
            "target_weeks": 4,
            "legacy_metrics_excluded": True,
        }
        state_root, _ = self.write_projection_revision(
            brief={
                "generated_at": "2026-09-23T23:00:00Z",
                "authority": {"value_proof_readiness": contradictory},
            }
        )
        self.start_projection_server(state_root)

        status, _, body = self.request("/agent-brief.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_source_drift")

    def test_symlink_artifact_is_rejected_even_when_target_hash_matches(self):
        state_root, revision_root = self.write_projection_revision()
        data_path = revision_root / "data.json"
        target = self.root / "outside-data.json"
        target.write_bytes(data_path.read_bytes())
        data_path.unlink()
        data_path.symlink_to(target)
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_artifact_unavailable")

    def test_invalid_pointer_revision_cannot_escape_state_root(self):
        state_root, _ = self.write_projection_revision()
        pointer_path = state_root / "current-revision.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        pointer["revision_id"] = "../outside"
        pointer_path.write_text(json.dumps(pointer), encoding="utf-8")
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_pointer_invalid")

    def test_stale_revision_fails_closed(self):
        state_root, _ = self.write_projection_revision(
            generated_at="2019-01-01T00:00:00Z",
            fresh_until="2019-01-01T00:10:00Z",
        )
        self.start_projection_server(state_root)

        status, _, body = self.request("/agent-brief.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_stale")
        health = json.loads(self.request("/health")[2])
        self.assertEqual(health["projection_status"], "STALE")
        self.assertEqual(health["state_revision"], "a" * 64)
        self.assertEqual(health["producer_root_oid"], "c" * 40)
        self.assertTrue(health["code_drift"])

    def test_excessive_freshness_window_is_not_accepted(self):
        state_root, revision_root = self.write_projection_revision()
        manifest_path = revision_root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        generated = datetime.fromisoformat(manifest["generated_at"].replace("Z", "+00:00"))
        manifest["fresh_until"] = (generated + timedelta(hours=1)).isoformat().replace(
            "+00:00", "Z"
        )
        manifest_body = json.dumps(manifest, sort_keys=True).encode()
        manifest_path.write_bytes(manifest_body)
        pointer_path = state_root / "current-revision.json"
        pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
        pointer["manifest_sha256"] = hashlib.sha256(manifest_body).hexdigest()
        pointer_path.write_text(json.dumps(pointer), encoding="utf-8")
        self.start_projection_server(state_root)

        status, _, body = self.request("/data.json")
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "projection_manifest_invalid")

    def test_value_endpoints_use_the_injected_snapshot_path(self):
        """A clean deployment must not silently read the legacy global snapshot."""
        self.registry.write_text(json.dumps({
            "generated_at": "2026-09-23T20:00:00Z",
            "panel_value": {
                "state": "proven",
                "samples": {"records": 32, "qualifying": 32},
            },
            "personal_value_truth": {
                "available": True,
                "event_ledger_sha256": "4" * 64,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {
                        "total_episodes": 0,
                        "weekly_samples": [],
                        "gate_gaps": ["no_episodes_observed"],
                    },
                },
            },
        }), encoding="utf-8")
        self.start_server()

        for route in (
            "/api/v1/agent/value-proof-readiness",
            "/api/v1/agent/brief",
        ):
            with self.subTest(route=route):
                status, _, body = self.request(route)
                self.assertEqual(status, 200)
                payload = json.loads(body)
                readiness = (
                    payload["value_proof_readiness"]
                    if route.endswith("/brief")
                    else payload
                )
                self.assertTrue(readiness["available"])
                self.assertEqual(readiness["state"], "NOT_PROVEN")
                self.assertEqual(readiness["samples"]["qualifying"], 0)
                self.assertEqual(readiness["samples"]["remaining"], 30)

    def test_projection_value_metrics_are_revision_bound_and_exclude_legacy_totals(self):
        state_root, _ = self.write_projection_revision(data={
            "generated_at": "2026-09-24T00:00:00Z",
            "personal_value_truth": {
                "available": True,
                "event_ledger_sha256": "4" * 64,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {
                        "total_episodes": 0,
                        "weekly_samples": [],
                        "gate_gaps": ["no_episodes_observed"],
                    },
                },
            },
        })
        self.start_projection_server(state_root)

        status, _, body = self.request("/api/v1/value/metrics")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertEqual(payload["value_proof_readiness"]["state"], "NOT_PROVEN")
        self.assertEqual(payload["value_proof_readiness"]["samples"]["qualifying"], 0)
        self.assertEqual(payload["value_proof_readiness"]["samples"]["remaining"], 30)
        self.assertEqual(payload["state_revision"], "a" * 64)
        self.assertEqual(payload["event_ledger_sha256"], "4" * 64)
        self.assertTrue(payload["legacy_metrics_excluded"])
        self.assertNotIn("north_star_v3", payload)
        self.assertNotIn("evidence_summary", payload)

    def test_server_rejects_cross_origin_null_origin_and_host_rebinding(self):
        self.start_server()
        for headers in [{"Origin": "https://attacker.example"}, {"Origin": "null"},
                        {"Sec-Fetch-Site": "cross-site"}, {"Host": "attacker.example"}]:
            with self.subTest(headers=headers):
                code, _, _ = self.request("/api/logs", headers)
                self.assertEqual(code, 403)

    def test_server_rejects_mutation_arbitrary_files_and_invalid_query(self):
        self.start_server()
        for method in ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"]:
            with self.subTest(method=method):
                self.assertEqual(self.request("/api/logs", method=method)[0], 405)
        for path in ["/events.jsonl", "/../events.jsonl", "/%2e%2e/events.jsonl", "/favicon.ico"]:
            self.assertEqual(self.request(path)[0], 404)
        for query in ["limit=201", "limit=0", "limit=-1", "limit=no", "source=unknown",
                      "source=/etc/passwd", "limit=1&limit=2", "path=/etc/passwd"]:
            self.assertEqual(self.request("/api/logs?" + query)[0], 400)

    def test_a_new_append_is_observed_without_restarting_server(self):
        self.start_server()
        before = json.loads(self.request("/api/logs")[2])
        with self.log.open("a") as stream:
            stream.write('{"ts":"2026-09-08T01:00:01Z","event":"new-append"}\n')
        after = json.loads(self.request("/api/logs")[2])
        self.assertEqual(len(after["events"]), len(before["events"]) + 1)
        self.assertEqual(after["events"][0]["event"], "new-append")
        self.assertNotEqual(after["sources"][0]["sha256"], before["sources"][0]["sha256"])

    def test_registered_document_and_current_envelope_are_served_as_plain_text(self):
        document = self.documents_root / "design.md"
        document.write_text("# 文档\n已登记。", encoding="utf-8")
        envelope = self.documents_root / "envelope.yaml"
        envelope.write_text("approval_state: in-review\n", encoding="utf-8")
        self.registry.write_text(json.dumps({"documents": [{"document_id": "ZX-DOC-TEST-001", "path": str(document)}],
                                             "envelope": {"path": str(envelope)}}), encoding="utf-8")
        self.start_server()
        status, headers, body = self.request("/document?id=ZX-DOC-TEST-001")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "text/plain; charset=utf-8")
        self.assertEqual(headers["X-Observer-Read-Mode"], "legacy-unpinned")
        self.assertEqual(body.decode(), "# 文档\n已登记。")
        self.assertEqual(self.request("/document?id=current-envelope")[2], envelope.read_bytes())

    def test_projection_document_reports_revision_bound_read_mode(self):
        document = self.documents_root / "design.md"
        document.write_text("# 修订绑定文档\n", encoding="utf-8")
        state_root, _ = self.write_projection_revision(
            data={
                "generation_id": "bound-generation",
                "documents": [
                    {
                        "document_id": "ZX-DOC-BOUND-001",
                        "path": str(document),
                        "sha256": hashlib.sha256(document.read_bytes()).hexdigest(),
                    }
                ],
            }
        )
        self.start_projection_server(state_root)

        status, headers, body = self.request("/document?id=ZX-DOC-BOUND-001")

        self.assertEqual(status, 200)
        self.assertEqual(body.decode(), "# 修订绑定文档\n")
        self.assertEqual(headers["X-Observer-Read-Mode"], "revision-bound")

    def test_projection_document_requires_and_verifies_registered_digest(self):
        document = self.documents_root / "design.md"
        document.write_text("# 原始内容\n", encoding="utf-8")
        state_root, _ = self.write_projection_revision(
            data={
                "generation_id": "bound-generation",
                "documents": [
                    {"document_id": "missing-digest", "path": str(document)},
                    {
                        "document_id": "content-drift",
                        "path": str(document),
                        "sha256": hashlib.sha256(document.read_bytes()).hexdigest(),
                    },
                ],
            }
        )
        self.start_projection_server(state_root)

        status, _, body = self.request("/document?id=missing-digest")
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["error"], "document_digest_unbound")

        document.write_text("# 已被改写\n", encoding="utf-8")
        status, _, body = self.request("/document?id=content-drift")
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["error"], "document_digest_mismatch")

    def test_original_html_document_cannot_execute(self):
        document = self.documents_root / "original.html"
        raw_html = "<html><script>throw new Error('must remain text')</script></html>"
        document.write_text(raw_html, encoding="utf-8")
        self.registry.write_text(json.dumps({"documents": [{"document_id": "ZX-DOC-HTML-001", "path": str(document)}]}), encoding="utf-8")
        self.start_server()
        status, headers, body = self.request("/document?id=ZX-DOC-HTML-001")
        self.assertEqual(status, 200)
        self.assertEqual(body.decode(), raw_html)
        self.assertEqual(headers["Content-Type"], "text/plain; charset=utf-8")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    def test_document_endpoint_rejects_unregistered_arbitrary_path_and_cross_origin(self):
        self.start_server()
        self.assertEqual(self.request("/document?id=unknown")[0], 404)
        for route in ["/document?path=/etc/passwd", "/document?id=../outside", "/document?id=a&id=b",
                      "/document?id=current-envelope&path=/etc/passwd", "/document"]:
            with self.subTest(route=route):
                self.assertEqual(self.request(route)[0], 400)
        self.assertEqual(self.request("/document?id=current-envelope", {"Origin": "null"})[0], 403)

    def test_document_endpoint_rejects_registry_paths_outside_root_and_symlinks(self):
        outside = self.root / "outside.txt"
        outside.write_text("PRIVATE OUTSIDE", encoding="utf-8")
        link = self.documents_root / "link.txt"
        link.symlink_to(outside)
        subdirectory_link = self.documents_root / "linked-dir"
        subdirectory_link.symlink_to(self.root, target_is_directory=True)
        self.registry.write_text(json.dumps({"documents": [
            {"document_id": "outside", "path": str(outside)},
            {"document_id": "traversal", "path": str(self.documents_root / ".." / "outside.txt")},
            {"document_id": "link", "path": str(link)},
            {"document_id": "linked-directory", "path": str(subdirectory_link / "outside.txt")},
            {"document_id": "nul", "path": str(self.documents_root / "file") + "\u0000.txt"},
        ]}), encoding="utf-8")
        self.start_server()
        for identifier in ["outside", "traversal", "link", "linked-directory", "nul"]:
            with self.subTest(identifier=identifier):
                status, _, body = self.request("/document?id=" + identifier)
                self.assertEqual(status, 403)
                self.assertNotIn(b"PRIVATE", body)

    def test_document_endpoint_rejects_oversized_nonregular_and_invalid_utf8(self):
        large = self.documents_root / "large.md"
        large.write_bytes(b"x" * 1048577)
        binary = self.documents_root / "invalid.md"
        binary.write_bytes(b"\xff\x00")
        self.registry.write_text(json.dumps({"documents": [
            {"document_id": "large", "path": str(large)},
            {"document_id": "directory", "path": str(self.documents_root)},
            {"document_id": "binary", "path": str(binary)},
        ]}), encoding="utf-8")
        self.start_server()
        self.assertEqual(self.request("/document?id=large")[0], 413)
        self.assertEqual(self.request("/document?id=directory")[0], 403)
        self.assertEqual(self.request("/document?id=binary")[0], 415)

    def test_value_metrics_and_deep_event_projection(self):
        val_log = self.root / "val.jsonl"
        val_log.write_text(json.dumps({
            "estimated_time_saved_seconds": 600, "net_saved_seconds": 570,
            "principal_id": "xiamingxing", "qualifying": True, "review_duration_seconds": 30,
            "run_id": "prod-e2e-001", "scene_id": "scene-inbox-to-decision", "verdict": "accept"
        }) + "\n" + json.dumps({
            "adjudication_id": "adj-001", "burden_minutes": 2.5, "decision_id": "intent-123",
            "principal_id": "principal:xiamingxing", "verdict": "accepted"
        }) + "\n" + json.dumps({
            "repo": "omostation", "pr_number": 1254, "title": "feat: test PR",
            "verdict": "accepted", "event": "merged", "additions": 140, "deletions": 10
        }) + "\n", encoding="utf-8")

        result = self.mod.collect_logs({"value_evidence": val_log})
        self.assertEqual(len(result["events"]), 3)
        summary = result.get("value_summary", {})
        self.assertEqual(summary["total_net_saved_seconds"], 570)
        self.assertEqual(summary["adjudications_count"], 1)
        self.assertEqual(summary["adjudications_accepted"], 1)
        self.assertEqual(summary["total_pr_delivered"], 1)
        self.assertEqual(summary["total_code_lines_delivered"], 150)

        ev_val = next(e for e in result["events"] if e.get("net_saved_seconds") == 570)
        self.assertEqual(ev_val["tier"], "P1")
        self.assertEqual(ev_val["phase"], "value_ledger")
        self.assertIn("570s", ev_val["summary"])

        ev_adj = next(e for e in result["events"] if e.get("burden_minutes") == 2.5)
        self.assertEqual(ev_adj["tier"], "P1")
        self.assertEqual(ev_adj["phase"], "adjudication")
        self.assertIn("2.5m", ev_adj["summary"])

    def test_default_collection_excludes_dashboard_refresh_noise(self):
        core_log = self.root / "core.jsonl"
        core_log.write_text(json.dumps({"event": "core_action", "status": "ok"}) + "\n", encoding="utf-8")
        refresh_log = self.root / "refresh.jsonl"
        refresh_log.write_text(json.dumps({"event": "refresh_heartbeat", "status": "ok"}) + "\n", encoding="utf-8")

        sources = {"core": core_log, "dashboard_refresh": refresh_log}
        result_all = self.mod.collect_logs(sources, source="all")
        self.assertEqual(len(result_all["events"]), 1)
        self.assertEqual(result_all["events"][0]["event"], "core_action")

        result_refresh = self.mod.collect_logs(sources, source="dashboard_refresh")
        self.assertEqual(len(result_refresh["events"]), 1)
        self.assertEqual(result_refresh["events"][0]["event"], "refresh_heartbeat")


if __name__ == "__main__":
    unittest.main()
