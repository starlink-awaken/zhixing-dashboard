"""Collector tests use fixture reads only; no files, network, or processes written."""
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import catalog_sources as c


class CatalogTests(unittest.TestCase):
    def sources(self):
        return {
            "docs/project-registry.yaml": {"projects": {"omo": {"layer": "L2", "role": "governance", "command": "do not export"}}},
            "docs/layer-contract.yaml": {"layers": {"L2": {"name": "engine", "projects": ["omo"]}}, "dependency_rules": {"allowed_directions": [{"from": ["L2"], "to": ["L0"]}]}},
            "docs/generated/capability-registry.yaml": {"mcp_servers": [{"id": "omo", "name": "OMO", "layer": "L2", "exists": True, "tools": ["audit"], "env": {"SECRET": "hidden"}}], "cli_commands": [{"name": "audit"}], "skills": [{"id": "inspect"}], "workflows": [{"id": "review"}], "bos_services": {"domains": {"governance": [{"uri": "bos://governance/omo/audit"}]}}},
            "projects/agora/etc/bos-services.yaml": {"services": [{"uri": "bos://governance/omo/audit", "domain": "governance", "package": "omo", "transport": "stdio", "status": "active", "command": ["hidden-command"], "env": {"PASSWORD": "hidden"}}]},
            c.MOF + "/m3.yaml": {"m3": {"elements": {"Element": {"id": "Element", "name": "Root"}}, "relations": {"Contains": {"name": "contains", "parent": "Relation"}}}},
            c.MOF + "/m2/agent.yaml": {"m2_type": "Agent", "Agent": {"m3_parent": "Component", "requiredProperties": {"name": {"type": "string"}}, "stateMachine": {"active": {"transitions": ["idle"]}}}},
            c.MOF + "/nodes/COMP-WS-omo.yaml": {"id": "COMP-WS-omo", "type": "Component", "properties": {"sfop_slot": "S", "credentials": "hidden"}},
            c.MOF + "/m0/snapshot.yaml": {"generated_at": "2026-09-01", "m1_node_count": 99, "daemon": {"healthy": True}},
        }

    def collect_fixture(self, sources=None):
        sources = self.sources() if sources is None else sources
        def scan(_reader, relative, pattern):
            return sorted(k for k in sources if k.startswith(relative + "/") and Path(k).match(pattern))
        with patch.object(c.Reader, "load", lambda _r, key: sources.get(key, {})), patch.object(c.Reader, "scan", scan):
            return c._collect(Path("/fixture"))

    def test_legally_empty_yaml_is_not_complete_catalog(self):
        raw = b"{}\n"
        with patch.object(Path, "stat", return_value=SimpleNamespace(st_size=len(raw))), \
                patch.object(Path, "open", side_effect=lambda *a, **k: io.BytesIO(raw)), \
                patch.object(c.Reader, "scan", return_value=[]):
            obj = c._collect(Path("/fixture"))
        self.assertEqual(obj["state"], "PARTIAL")
        self.assertTrue(obj["partial"])
        failed_sources = {x["source"] for x in obj["errors"]}
        for source in ("docs/project-registry.yaml", "docs/layer-contract.yaml",
                       "docs/generated/capability-registry.yaml", "projects/agora/etc/bos-services.yaml",
                       c.MOF + "/m3.yaml", c.MOF + "/m0/snapshot.yaml"):
            self.assertIn(source, failed_sources)
        self.assertIsNone(obj["bos_projection_comparison"]["uri_set_equal"])
        self.assertEqual(obj["bos_projection_comparison"]["state"], "UNPROVABLE")

    def test_missing_bos_registry_cannot_compare_as_empty(self):
        sources = self.sources()
        sources["projects/agora/etc/bos-services.yaml"] = {}
        sources["docs/generated/capability-registry.yaml"]["bos_services"] = {"domains": {}}
        obj = self.collect_fixture(sources)
        self.assertTrue(obj["partial"])
        self.assertIsNone(obj["bos_projection_comparison"]["uri_set_equal"])
        self.assertEqual(obj["bos_projection_comparison"]["state"], "UNPROVABLE")

    def test_invalid_bos_projection_cannot_compare_as_empty(self):
        sources = self.sources()
        sources["projects/agora/etc/bos-services.yaml"] = {"services": []}
        sources["docs/generated/capability-registry.yaml"]["bos_services"] = {"domains": []}
        obj = self.collect_fixture(sources)
        self.assertTrue(obj["partial"])
        self.assertIsNone(obj["bos_projection_comparison"]["uri_set_equal"])
        self.assertEqual(obj["bos_projection_comparison"]["state"], "UNPROVABLE")

    def test_computed_counts_and_provider_map(self):
        obj = self.collect_fixture()
        self.assertEqual(obj["state"], "OBSERVED")
        self.assertEqual(obj["counts"]["capabilities"], 6)
        self.assertEqual(obj["counts"]["by_kind"], {"bos": 1, "cli": 1, "mcp_server": 1, "mcp_tool": 1, "skill": 1, "workflow": 1})
        self.assertEqual(obj["counts"]["bos_by_domain"], {"governance": 1})

    def test_whitelist_does_not_export_command_env_or_credentials(self):
        raw = json.dumps(self.collect_fixture())
        for word in ("hidden-command", "credentials", "PASSWORD", "SECRET", "do not export"):
            self.assertNotIn(word, raw)

    def test_declaration_never_becomes_health(self):
        obj = self.collect_fixture()
        self.assertIsNone(obj["bos_services"][0]["online"])
        self.assertEqual(obj["capabilities"][0]["exists_basis"], "registry_declaration")
        self.assertEqual(obj["mof"]["m0"]["health"], "NOT_PROVEN")
        self.assertEqual(obj["dependency_rules"]["allowed_directions"][0]["evidence_class"], "allowed_policy")

    def test_model_states_are_real_schema_edges(self):
        obj = self.collect_fixture()
        self.assertEqual(obj["mof"]["models"][0]["transitions"], [{"from": "active", "to": "idle"}])
        self.assertTrue(obj["mof"]["sample_partial"])

    def test_yaml_frontmatter_and_body_both_loaded(self):
        raw = b"---\ntype: ssot\n---\nservices: []\n"
        reader = c.Reader(Path("/fixture"))
        with patch.object(Path, "stat", return_value=SimpleNamespace(st_size=len(raw))), patch.object(Path, "open", return_value=io.BytesIO(raw)):
            obj = reader.load("sample.yaml")
        self.assertEqual(obj["services"], [])
        self.assertEqual(reader.sources[0]["document_count"], 2)
        self.assertEqual(reader.sources[0]["sha256"], c.hashlib.sha256(raw).hexdigest())

    def test_parse_error_does_not_echo_source_secret(self):
        raw = b"bad: [\npassword: secret-value"
        reader = c.Reader(Path("/fixture"))
        with patch.object(Path, "stat", return_value=SimpleNamespace(st_size=len(raw))), patch.object(Path, "open", return_value=io.BytesIO(raw)):
            self.assertEqual(reader.load("bad.yaml"), {})
        self.assertEqual(reader.errors[0]["code"], "yaml_parse_error")
        self.assertNotIn("secret-value", json.dumps(reader.errors))

    def test_missing_and_oversize_are_explicit(self):
        reader = c.Reader(Path("/fixture"))
        with patch.object(Path, "stat", side_effect=FileNotFoundError):
            reader.load("absent.yaml")
        with patch.object(Path, "stat", return_value=SimpleNamespace(st_size=c.MAX_FILE_BYTES + 1)), patch.object(Path, "open") as opened:
            reader.load("huge.yaml")
            opened.assert_not_called()
        self.assertEqual([x["code"] for x in reader.errors], ["missing", "byte_budget"])

    def test_outside_root_is_not_read(self):
        reader = c.Reader(Path("/fixture"))
        with patch.object(Path, "open") as opened:
            reader.load("../private.yaml")
            opened.assert_not_called()
        self.assertEqual(reader.errors[0]["code"], "outside_workspace")

    def test_sensitive_scalar_redaction(self):
        result = c._text("api_key=abc123 bearer abc123 https://user:password@example.test")
        self.assertNotIn("abc123", result)
        self.assertNotIn("user:password", result)

    def test_record_budget_marks_partial(self):
        with patch.object(c, "MAX_RECORDS", 2):
            result = self.collect_fixture()
        self.assertEqual(len(result["capabilities"]), 2)
        self.assertIn("capabilities:record_budget", result["partial_reasons"])

    def test_missing_bos_projection_not_silently_equal(self):
        sources = self.sources()
        del sources["docs/generated/capability-registry.yaml"]["bos_services"]
        obj = self.collect_fixture(sources)
        comparison = obj["bos_projection_comparison"]
        self.assertIsNone(comparison["uri_set_equal"])
        self.assertEqual(comparison["state"], "UNPROVABLE")
        self.assertEqual(comparison["missing_from_projection"], [])
        self.assertEqual(comparison["declared_domain_differs_from_uri_count"], 0)


if __name__ == "__main__":
    unittest.main()
