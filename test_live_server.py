"""Contract tests use only temporary logs and an ephemeral loopback listener."""
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError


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
        self.assertTrue(health["read_only"])
        self.assertEqual(health["service"], "zhixing-dashboard-live")
        code, headers, body = self.request("/api/logs?source=test&limit=1", {"Origin": self.origin})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["events"][0]["event"], "test-event")
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(headers["Cache-Control"], "no-store")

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
        self.assertEqual(body.decode(), "# 文档\n已登记。")
        self.assertEqual(self.request("/document?id=current-envelope")[2], envelope.read_bytes())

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
