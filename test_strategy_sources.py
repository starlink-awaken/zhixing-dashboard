"""Fixture-only tests for the bounded strategic source collector."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import strategy_sources as s


NOW = "2026-09-08T04:00:00+00:00"


class StrategySourceTests(unittest.TestCase):
    def make_roots(self):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        workspace = root / "Workspace"
        library = root / "Library"
        app = root / "app"
        workspace.mkdir(); library.mkdir(); app.mkdir()
        return temporary, workspace, library, app

    @staticmethod
    def write(path, body):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def test_empty_sources_are_partial_with_explicit_states(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        self.assertEqual(result["state"], "PARTIAL")
        self.assertTrue(result["source_states"])
        self.assertTrue(all({"id", "path", "status", "sha256", "observed_at"} <= set(row)
                            for row in result["source_states"]))
        self.assertGreater(result["counts"]["errors"], 0)

    def test_whitelists_records_and_never_exports_private_fields(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        self.write(workspace / ".git/HEAD", "0123456789abcdef0123456789abcdef01234567\n")
        self.write(workspace / ".omo/_delivery/agent-workflows/runs/run-1.yaml", """
run_id: run-1
workflow_id: bet-execution
bet_id: BET-Y1Q1-T1-01
actor: verifier
status: active
created_at: 2026-09-08T00:00:00Z
updated_at: 2026-09-08T01:00:00Z
prompt: SYNTHETIC_PRIVATE_PROMPT
context: {password: SYNTHETIC_PRIVATE_PASSWORD}
commands: [SYNTHETIC_PRIVATE_COMMAND]
work_packet:
  packet_id: WP-1
  bet_id: BET-Y1Q1-T1-01
  spec_binding: {spec_ref: repo://spec.md, content_digest: "sha256:aaaa"}
  acceptance: {done_when: [{id: AC-1}], verify: [{id: V-1}]}
work_packet_hash: "sha256:bbbb"
evidence: [receipt://run-1, "free-form proof with python3 dangerous-command"]
""")
        self.write(workspace / ".omo/debt/items/D-1.yaml", """
id: D-1
title: Visible debt
severity: high
lifecycle_state: active
owner: governance
bet_ref: BET-Y1Q1-T1-01
evidence_refs: [receipt://debt]
secret: SYNTHETIC_PRIVATE_DEBT
""")
        self.write(workspace / ".omo/_truth/registry/memory-os.yaml", """
memory_types: [{id: semantic, description: Stable facts}]
intent_routes: [{intent: general, primary: [kos], secondary: [gbrain]}]
adapters: {kos: {status: ready}, secret_adapter: {token: SYNTHETIC_PRIVATE_TOKEN}}
env_defaults: {PASSWORD: SYNTHETIC_PRIVATE_MEMORY}
""")
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        encoded = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("SYNTHETIC_PRIVATE", encoded)
        self.assertEqual(result["records"]["runs"][0]["id"], "run-1")
        self.assertEqual(result["records"]["runs"][0]["done_when_count"], 1)
        self.assertEqual(result["records"]["runs"][0]["facts"]["evidence_refs"], ["receipt://run-1"])
        self.assertEqual(result["records"]["runs"][0]["source"]["repository_sha"],
                         "0123456789abcdef0123456789abcdef01234567")
        self.assertEqual(result["records"]["issues"][0]["facts"]["lifecycle_state"], "active")
        self.assertEqual(result["knowledge"]["memory_types"][0]["id"], "semantic")
        self.assertEqual(result["knowledge"]["intent_routes"][0]["primary"], ["kos"])

    def test_invalid_yaml_and_oversize_files_are_errors_not_empty_success(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        self.write(workspace / ".omo/debt/items/bad.yaml", "bad: [yaml\n")
        oversized = workspace / ".omo/debt/items/huge.yaml"
        self.write(oversized, "x" * 200)
        with patch.object(s, "MAX_FILE_BYTES", 64):
            result = s._collect_strategy_sources(workspace, library, app, NOW)
        by_path = {row["path"]: row for row in result["source_states"]}
        self.assertEqual(by_path["workspace:.omo/debt/items/bad.yaml"]["reason"], "yaml_parse_error")
        self.assertEqual(by_path["workspace:.omo/debt/items/huge.yaml"]["reason"], "file_size_budget")
        self.assertEqual(result["state"], "PARTIAL")

    def test_retro_explicit_and_exact_basename_relations_stay_distinct(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        self.write(workspace / ".omo/_knowledge/retros/explicit.md", """---
title: Explicit retro
bet: BET-Y1Q1-T1-02
status: active
---
# Explicit retro
""")
        self.write(workspace / ".omo/_knowledge/retros/BET-Y1Q1-T1-03.md", """---
title: Filename retro
status: active
---
# Filename retro
""")
        self.write(workspace / ".omo/_knowledge/retros/mentions-BET-Y1Q1-T1-04.md", "# not an exact basename\n")
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        rows = {row["id"]: row for row in result["records"]["retros"]}
        self.assertEqual(rows["retro:explicit"]["relation_basis"], "explicit_field")
        self.assertEqual(rows["retro:BET-Y1Q1-T1-03"]["relation_basis"], "filename_inferred")
        self.assertEqual(rows["retro:mentions-BET-Y1Q1-T1-04"]["bet_refs"], [])

    def test_retro_full_scan_does_not_report_sample_budget_at_current_limit(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        for index in range(501):
            self.write(workspace / f".omo/_knowledge/retros/BET-Y1Q1-T1-{index:03d}.md", "# Retro\n")
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        self.assertEqual(result["counts"]["retros"], 501)
        self.assertEqual(result["counts"]["discovered"]["retros"]["discovered"], 501)
        self.assertEqual(result["counts"]["discovered"]["retros"]["read"], 501)
        self.assertEqual(result["counts"]["discovered"]["retros"]["truncated"], 0)
        self.assertNotIn("retros:sample_budget", result["partial_reasons"])

    def test_document_paths_cannot_escape_library_and_model_is_optional(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        self.write(library / ".library/registry.yaml", """
documents:
  - document_id: DOC-OK
    path: ../safe.md
    title: Safe
    approval_state: in-review
    authority_class: advisory
    relations: {derives_from: [DOC-UP]}
  - document_id: DOC-ESCAPE
    path: ../../outside.md
    title: Escape
""")
        self.write(library / "safe.md", "---\ntitle: Safe\n---\n# Alpha\n## Beta\nsecret body SYNTHETIC_PRIVATE_BODY\n")
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        self.assertEqual([d["id"] for d in result["documents"]], ["DOC-OK"])
        self.assertEqual([x["title"] for x in result["documents"][0]["sections"]], ["Alpha", "Beta"])
        self.assertNotIn("SYNTHETIC_PRIVATE_BODY", json.dumps(result))
        self.assertIsNone(result["model"])
        self.assertTrue(any(row.get("reason") == "outside_allowlisted_root" for row in result["source_states"]))

    def test_registered_generated_html_is_metadata_only_without_body_leak(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        digest = "a" * 64
        self.write(library / ".library/registry.yaml", f"""
documents:
  - document_id: DOC-HTML
    path: ../generated.html
    title: Generated view
    document_type: local-readonly-observatory
    content_sha256: {digest}
    approval_state: not-requested
    authority_class: advisory
""")
        self.write(library / "generated.html", "<html>SYNTHETIC_PRIVATE_EMBEDDED_DASHBOARD</html>")
        result = s._collect_strategy_sources(workspace, library, app, NOW)
        self.assertEqual(result["documents"][0]["sections"], [])
        self.assertEqual(result["documents"][0]["sha256"], digest)
        self.assertEqual(result["documents"][0]["observation_scope"], "registry_metadata_only")
        state = next(row for row in result["source_states"] if row["path"] == "library:generated.html")
        self.assertEqual(state["status"], "METADATA_ONLY")
        self.assertNotIn("SYNTHETIC_PRIVATE_EMBEDDED_DASHBOARD", json.dumps(result))

    def test_model_detail_example_and_contradiction_receipts_survive_end_to_end(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        detail_nodes = [{"id": f"detail-{index}", "label": f"Detail {index}", "kind": "entity",
                         "source_key": "W", "section": "§1", "line": index + 1}
                        for index in range(20)]
        conflicts = [{"id": f"C-{index}", "title": f"Conflict {index}", "severity": "high",
                      "source_refs": [{"source_key": "W", "section": "§1", "line": index + 1,
                                       "statement": f"Statement {index}"}],
                      "next_action": f"Review {index}", "candidate_key": f"review-{index}"}
                     for index in range(3)]
        model = {"schema": "strategy-model/v1", "macro": {"node_limit": 23, "node_count": 1,
            "nodes": [{"id": "S1", "label": "System", "detail_nodes": ["detail-0"]}], "edges": [],
            "detail_example": {"title": "Drill", "note": "Presentation only", "nodes": detail_nodes,
                               "relations": []}}, "source_documents": {}, "loops": [],
            "contradictions": conflicts}
        self.write(app / "strategy_model.json", json.dumps(model, ensure_ascii=False))
        collected = s._collect_strategy_sources(workspace, library, app, NOW)
        import strategy_projection as projection
        projected = projection.build_strategy({}, collected)
        self.assertEqual(len(projected["model"]["macro"]["detail_example"]["nodes"]), 20)
        self.assertEqual(len(projected["model"]["contradictions"]), 3)
        self.assertEqual(projected["model"]["contradictions"][0]["source_refs"][0]["statement"], "Statement 0")
        self.assertEqual(projected["model"]["contradictions"][0]["next_action"], "Review 0")

    def test_knowledge_records_use_only_skill_headers_workflow_metadata_and_memory_taxonomy(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        self.write(workspace / ".git/HEAD", "0123456789abcdef0123456789abcdef01234567\n")
        self.write(workspace / ".agents/skills/safe/SKILL.md", """---
name: safe-skill
description: Visible skill description
version: 2
owner: knowledge-team
last-reviewed: 2026-09-01
prompt: SYNTHETIC_PRIVATE_SKILL_PROMPT
---
""" + ("SYNTHETIC_PRIVATE_SKILL_BODY\n" * 1000))
        self.write(workspace / ".omo/_truth/registry/agent-workflows/workflows/safe.yaml", """
id: safe-workflow
title: Safe workflow
purpose: Visible workflow purpose
status: active
version: 3
run_frequency: on_demand
agents: {roles: [engineering-agent, verifier]}
phases:
  preflight:
    - id: metadata-check
      command: [SYNTHETIC_PRIVATE_WORKFLOW_COMMAND]
env: {TOKEN: SYNTHETIC_PRIVATE_WORKFLOW_TOKEN}
""")
        self.write(workspace / ".omo/_truth/registry/memory-os.yaml", """
memory_types:
  - {id: semantic, description: Stable facts}
intent_routes:
  - {intent: general, primary: [kos, gbrain], secondary: [mem0]}
env_defaults: {PASSWORD: SYNTHETIC_PRIVATE_MEMORY_PASSWORD}
""")
        collected = s._collect_strategy_sources(workspace, library, app, NOW)
        records = collected["records"]["knowledge"]
        self.assertEqual({row["kind"] for row in records}, {"skill", "workflow", "memory_type", "memory_route"})
        skill = next(row for row in records if row["kind"] == "skill")
        self.assertEqual(skill["facts"]["description"], "Visible skill description")
        self.assertTrue(skill["source"]["hash_scope"].startswith("prefix:"))
        workflow = next(row for row in records if row["kind"] == "workflow")
        self.assertEqual(workflow["facts"]["roles"], ["engineering-agent", "verifier"])
        self.assertEqual(workflow["facts"]["phase_ids"], ["preflight"])
        encoded = json.dumps(collected, ensure_ascii=False)
        self.assertNotIn("SYNTHETIC_PRIVATE", encoded)

        import strategy_projection as projection
        projected = projection.build_strategy({}, collected)
        self.assertEqual({row["kind"] for row in projected["records"]["knowledge"]},
                         {"skill", "workflow", "memory_type", "memory_route"})

    def test_actual_knowledge_registry_ids_and_counts(self):
        collected = s.collect_strategy_sources()
        records = collected["records"]["knowledge"]
        by_kind = {kind: [row for row in records if row["kind"] == kind]
                   for kind in ("skill", "workflow", "memory_type", "memory_route")}
        self.assertEqual(len(by_kind["skill"]), 42)
        self.assertEqual(len(by_kind["workflow"]), 25)
        self.assertEqual({row["facts"]["name"] for row in by_kind["memory_type"]},
                         {"working", "episodic", "semantic", "procedural", "institutional", "governance_ref"})
        self.assertEqual(len(by_kind["memory_route"]), 8)

    def test_file_budget_truncation_is_counted(self):
        temporary, workspace, library, app = self.make_roots()
        self.addCleanup(temporary.cleanup)
        for index in range(6):
            self.write(workspace / f".omo/_delivery/agent-workflows/runs/{index}.yaml",
                       f"run_id: run-{index}\nstatus: closed\n")
        with patch.object(s, "MAX_FILES", 3):
            result = s._collect_strategy_sources(workspace, library, app, NOW)
        self.assertLessEqual(result["budgets"]["files_read"], 3)
        self.assertGreater(result["counts"]["truncated"], 0)
        self.assertEqual(result["state"], "PARTIAL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
