"""Pure projection tests for the strategic observatory."""
from __future__ import annotations

import copy
import json
import unittest

import strategy_projection as p


NOW = "2026-09-08T04:00:00+00:00"
REMOTE = {"path": "github://org/repo@" + "a" * 40 + "/ledger.yaml",
          "sha256": "b" * 64, "observed_at": NOW}


def snapshot():
    return {
        "observed_at": NOW,
        "portfolio": {
            "state": "OBSERVED", "source": REMOTE["path"], "sha": "a" * 40,
            "ledger_sha256": REMOTE["sha256"], "observed_at": NOW,
            "vision": {"id": "VISION-1", "statement": "Useful outcomes", "required_objectives": ["OBJ-1"]},
            "objectives": [{"id": "OBJ-1", "statement": "Trust", "key_results": [
                {"id": "KR-1", "metric": "trust_rate", "status": "proven",
                 "baseline": {"status": "unmeasured", "value": 0},
                 "target": {"operator": "gte", "value": 0.8}, "evidence_refs": []}]}],
            "campaigns": [{"id": "CMP-1", "title": "Campaign", "objective_refs": ["OBJ-1"],
                           "required_milestones": ["MS-1"], "status": "active"}],
            "milestones": [{"id": "MS-1", "campaign_ref": "CMP-1", "required_bets": ["BET-1"],
                            "required_krs": ["KR-1"], "status": "active"}],
            "bet_records": [{"id": "BET-1", "title": "Deliver", "status": "active",
                             "portfolio_binding": {"campaign_ref": "CMP-1", "objective_refs": ["OBJ-1"],
                                                   "kr_refs": ["KR-1"]},
                             "accepted_specifications": [{"spec_ref": "repo://spec.md", "content_digest": "sha256:1234"}],
                             "completion_evidence": {"code": ["receipt://code"], "tests": ["receipt://tests"]},
                             "parent_bet_id": None, "done_when_count": 1, "verify_count": 1,
                             "retro": {"required": True, "ref": None}}],
            "nonterminal": [{"id": "BET-1"}],
        },
    }


def supplemental():
    return {
        "observed_at": NOW,
        "state": "OBSERVED",
        "source_states": [],
        "documents": [{"id": "DOC-1", "title": "Doc", "path": "/library/doc.md",
                       "sha256": "d" * 64, "observed_at": NOW, "approval_state": "in-review",
                       "authority_class": "advisory", "observation_scope": "content_hash_and_heading_index",
                       "sections": [], "relations": {}}],
        "model": None,
        "records": {"runs": [], "retros": [], "issues": []},
        "knowledge": {},
        "metrics_observations": {},
        "counts": {},
    }


class StrategyProjectionTests(unittest.TestCase):
    def test_review_candidates_have_gap_specific_exit_and_dependency_conditions(self):
        gaps = [{'kind': kind, 'entity_id': 'REF-' + str(i), 'title': kind, 'source': REMOTE,
                 'next_action': 'review exact source'}
                for i, kind in enumerate(('duplicate_id', 'missing_reference', 'knowledge_projection_drift'))]
        result = p._proposals(gaps)
        self.assertEqual(len({tuple(row['acceptance']) for row in result}), 3)
        self.assertGreater(len({tuple(row['dependencies']) for row in result}), 1)
        for row in result:
            self.assertIn(row['upstream_refs'][0], ' '.join(row['acceptance']))
            self.assertEqual(row['source_refs'][0]['sha256'], REMOTE['sha256'])
            self.assertIsNone(row['formal_bet_id'])

    def test_candidate_owner_is_unique_source_declaration_not_an_assignment(self):
        gaps = [{'kind': 'missing_reference', 'entity_id': 'raw-1', 'title': 'Gap', 'source': REMOTE}]
        nodes = [{'id': 'bet:raw-1', 'kind': 'bet', 'facts': {'raw_id': 'raw-1', 'owner': 'specific-owner'}}]
        candidate = p._proposals(gaps, nodes)[0]
        self.assertEqual(candidate['owner_role'], 'specific-owner')
        self.assertEqual(candidate['owner_basis'], 'unique_entity_owner_declaration')
        self.assertIsNone(candidate['assigned_agent'])
        duplicate = dict(nodes[0], id='bet:raw-1~2')
        ambiguous = p._proposals(gaps, nodes + [duplicate])[0]
        self.assertEqual(ambiguous['owner_basis'], 'owner_unresolved')
        self.assertNotEqual(ambiguous['owner_role'], 'specific-owner')

    def test_empty_sources_return_partial_schema_not_false_success(self):
        result = p.build_strategy({}, {})
        self.assertEqual(result["state"], "PARTIAL")
        self.assertEqual(result["trace"]["nodes"], [])
        self.assertTrue(result["trace"]["gaps"])
        self.assertEqual({m["dimension"] for m in result["metrics"]},
                         {"value", "trust", "operational", "learning", "continuity", "holdability"})
        self.assertTrue(all(m["current"] is None and m["normalization"]["score"] is None
                            for m in result["metrics"]))

    def test_trace_uses_namespaced_unique_ids_and_keeps_duplicate_gap(self):
        raw = snapshot()
        raw["portfolio"]["objectives"].append(copy.deepcopy(raw["portfolio"]["objectives"][0]))
        result = p.build_strategy(raw, supplemental())
        ids = [node["id"] for node in result["trace"]["nodes"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(any(g["kind"] == "duplicate_id" and g["entity_id"] == "OBJ-1"
                            for g in result["trace"]["gaps"]))
        objective = next(node for node in result["trace"]["nodes"] if node["kind"] == "objective")
        self.assertEqual(objective["facts"]["raw_id"], "OBJ-1")

    def test_cycles_missing_refs_and_relation_basis_are_preserved(self):
        raw = snapshot()
        raw["portfolio"]["bet_records"].append({"id": "BET-2", "title": "Second", "status": "active",
            "parent_bet_id": "BET-1", "depends_on": ["BET-1", "BET-MISSING"]})
        raw["portfolio"]["bet_records"][0]["parent_bet_id"] = "BET-2"
        result = p.build_strategy(raw, supplemental())
        self.assertTrue(result["trace"]["cycles"])
        self.assertTrue(any(g["kind"] == "missing_reference" and g["entity_id"] == "BET-MISSING"
                            for g in result["trace"]["gaps"]))
        self.assertTrue(all(edge["relation_basis"] == "explicit_field" for edge in result["trace"]["edges"]
                            if edge["relation"] in {"depends_on", "parent_bet"}))

    def test_declared_status_conflict_does_not_promote_measurement(self):
        raw = snapshot()
        result = p.build_strategy(raw, supplemental())
        kr = next(node for node in result["trace"]["nodes"] if node["kind"] == "kr")
        self.assertEqual(kr["status"], "proven")
        self.assertEqual(kr["facts"]["status_basis"], "remote_declaration")
        metric = next(m for m in result["metrics"] if m["id"] == "kr:KR-1")
        self.assertIsNone(metric["baseline"])
        self.assertIsNone(metric["current"])
        self.assertEqual(metric["verdict"], "UNMEASURED")
        self.assertIn("declared_status_proven_without_numeric_observation", metric["missing_reason"])

    def test_unmeasured_weekly_zero_is_unknown_and_same_week_is_one_window(self):
        extra = supplemental()
        extra["metrics_observations"] = {"weekly_value": [
            {"week_iso": "2026-W36", "status": "unmeasured", "weekly_adoption_rate": 0,
             "signals_count": 0, "accepted_by_principal": 0, "blockers": ["event-ledger-missing"],
             "observed_at": "2026-09-05T08:00:00Z"},
            {"week_iso": "2026-W36", "status": "unmeasured", "weekly_adoption_rate": 0,
             "signals_count": 0, "accepted_by_principal": 0, "blockers": ["event-ledger-missing"],
             "observed_at": "2026-09-05T08:01:00Z"}]}
        result = p.build_strategy(snapshot(), extra)
        metric = next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption")
        self.assertIsNone(metric["current"])
        self.assertIsNone(metric["numerator"])
        self.assertIsNone(metric["denominator"])
        self.assertIn("event-ledger-missing", metric["missing_reason"])
        self.assertEqual(metric["facts"]["unique_observed_weeks"], 1)
        self.assertEqual(metric["facts"]["records_observed"], 2)

    def test_binding_coverage_and_full_chain_readiness_are_separate(self):
        raw = snapshot()
        result = p.build_strategy(raw, supplemental())
        metric = next(m for m in result["metrics"] if m["id"] == "diagnostic:portfolio_structural_coverage")
        self.assertEqual(metric["numerator"], 1)
        self.assertEqual(metric["denominator"], 1)
        self.assertEqual(metric["current"], 1.0)
        self.assertEqual(metric["category"], "diagnostic")
        self.assertIn("portfolio_binding", metric["facts"]["definition"])
        self.assertEqual(metric["facts"]["denominator_scope"], "remote nonterminal BET IDs")
        full = next(m for m in result["metrics"] if m["id"] == "diagnostic:full_chain_coverage")
        self.assertEqual((full["numerator"], full["denominator"], full["current"]), (0, 1, 0.0))
        self.assertIn("accepted specification", full["facts"]["definition"])
        self.assertTrue(any(g["kind"] == "retro_missing" for g in result["trace"]["gaps"]))
        self.assertFalse(any("True" in json.dumps(node) and node["kind"] == "retro"
                             for node in result["trace"]["nodes"]))

    def test_fully_valid_chain_can_reach_one_without_becoming_vision_progress(self):
        raw = snapshot()
        bet = raw["portfolio"]["bet_records"][0]
        bet["accepted_specifications"][0].update({"decision_ref": "decision://accepted/BET-1",
                                                  "spec_version": "1.0.0", "content_digest": "d" * 64})
        bet["completion_evidence"] = {"overall_state": "delivery_accepted", "axes": {
            name: {"status": "PROVEN", "evidence_refs": [{"ref": f"receipt://{name}", "sha256": "c" * 64}]}
            for name in ("engineering", "operational", "value")}}
        bet["retro"] = {"required": True, "ref": "repo://retro/BET-1.md"}
        result = p.build_strategy(raw, supplemental())
        full = next(m for m in result["metrics"] if m["id"] == "diagnostic:full_chain_coverage")
        self.assertEqual((full["numerator"], full["denominator"], full["current"]), (1, 1, 1.0))
        self.assertEqual(full["category"], "diagnostic")
        self.assertIn("excluded from vision progress", full["normalization"]["reason"])

    def test_short_digests_and_non_finite_numbers_never_become_proof_or_json_values(self):
        raw = snapshot()
        bet = raw["portfolio"]["bet_records"][0]
        bet["accepted_specifications"][0].update({"decision_ref": "decision://accepted/BET-1",
                                                  "spec_version": "1.0.0", "content_digest": "abcd1234"})
        bet["completion_evidence"] = {"axes": {name: {"status": "PROVEN", "evidence_refs": [
            {"ref": f"receipt://{name}", "sha256": "abcd1234"}]} for name in ("engineering", "operational", "value")}}
        bet["retro"] = {"required": False}
        raw["portfolio"]["objectives"][0]["key_results"][0].update(
            {"current": float("nan"), "observation_status": "measured"})
        extra = supplemental()
        extra["metrics_observations"] = {"weekly_value": [{"week_iso": "2026-W36", "status": "measured",
            "signals_count": 1, "accepted_by_principal": 1, "weekly_adoption_rate": float("inf"),
            "observed_at": NOW}]}
        result = p.build_strategy(raw, extra)
        full = next(m for m in result["metrics"] if m["id"] == "diagnostic:full_chain_coverage")
        self.assertEqual(full["numerator"], 0)
        self.assertIsNone(next(m for m in result["metrics"] if m["id"] == "kr:KR-1")["current"])
        self.assertIsNone(next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption")["current"])
        json.dumps(result, allow_nan=False)

    def test_stale_remote_snapshot_keeps_trace_but_suppresses_numeric_diagnostics(self):
        raw = snapshot()
        raw["source_states"] = {"portfolio": {"status": "STALE_UNAVAILABLE",
                                                "last_success_at": NOW,
                                                "last_attempt_at": "2026-09-08T05:00:00+00:00",
                                                "error_class": "TimeoutExpired"}}
        result = p.build_strategy(raw, supplemental())
        self.assertTrue(any(node["kind"] == "bet" for node in result["trace"]["nodes"]))
        portfolio_state = next(row for row in result["source_states"] if row["id"] == "source:remote-portfolio")
        self.assertEqual(portfolio_state["status"], "STALE_UNAVAILABLE")
        for metric_id in ("diagnostic:portfolio_structural_coverage", "diagnostic:full_chain_coverage"):
            metric = next(m for m in result["metrics"] if m["id"] == metric_id)
            self.assertIsNone(metric["current"])
            self.assertIsNone(metric["normalization"]["score"])
            self.assertEqual(metric["verdict"], "STALE")

    def test_run_and_retro_edges_keep_explicit_vs_filename_inference(self):
        extra = supplemental()
        extra["records"] = {
            "runs": [{"id": "run-1", "title": "run-1", "kind": "run", "status": "closed",
                      "source": {"path": "workspace:run.yaml", "sha256": "1" * 64, "observed_at": NOW},
                      "observed_at": NOW, "bet_refs": ["BET-1"], "relation_basis": "explicit_field",
                      "facts": {"packet_id": "WP-1", "spec_ref": "repo://spec.md"}}],
            "retros": [{"id": "retro:BET-1", "title": "Retro", "kind": "retro", "status": "active",
                        "source": {"path": "workspace:BET-1.md", "sha256": "2" * 64, "observed_at": NOW},
                        "observed_at": NOW, "bet_refs": ["BET-1"], "relation_basis": "filename_inferred",
                        "facts": {}}], "issues": []}
        result = p.build_strategy(snapshot(), extra)
        bases = {(edge["relation"], edge["relation_basis"]) for edge in result["trace"]["edges"]}
        self.assertIn(("run_for", "explicit_field"), bases)
        self.assertIn(("retro_for", "filename_inferred"), bases)

    def test_observed_inventory_and_declared_catalog_projection_are_not_conflated(self):
        raw = snapshot()
        raw["catalog"] = {"counts": {"by_kind": {"skill": 40, "workflow": 24}}}
        extra = supplemental()
        extra["knowledge"] = {"inventory": {
            "skills": {"observed": 42, "basis": "allowlisted_path_inventory"},
            "workflows": {"observed": 25, "basis": "allowlisted_path_inventory"}}}
        result = p.build_strategy(raw, extra)
        compared = result["knowledge"]["inventory_comparison"]
        self.assertEqual(compared["skills"], {"observed": 42, "declared": 40, "status": "DRIFT",
                                                "observed_basis": "allowlisted_path_inventory",
                                                "declared_basis": "catalog_projection"})
        self.assertEqual(compared["workflows"]["status"], "DRIFT")

    def test_source_model_issue_and_inventory_findings_enter_review_loop(self):
        raw = snapshot()
        raw["catalog"] = {"counts": {"by_kind": {"skill": 40, "workflow": 24}}}
        extra = supplemental()
        extra["source_states"] = [{"id": "source:gap", "path": "workspace:.omo/debt/gap-registry.yaml",
                                   "status": "ERROR", "sha256": None, "observed_at": NOW,
                                   "reason": "yaml_parse_error"}]
        extra["model"] = {"macro": {"nodes": [], "edges": []}, "source_documents": {}, "loops": [],
                          "contradictions": [{"id": "C-1", "title": "Ordering mismatch", "status": "open",
                                              "source_keys": ["W", "B"]}]}
        extra["knowledge"] = {"inventory": {
            "skills": {"observed": 42, "basis": "allowlisted_path_inventory"},
            "workflows": {"observed": 25, "basis": "allowlisted_path_inventory"}}}
        extra["records"]["issues"] = [
            {"id": "issue:conflict", "title": "Conflict", "kind": "issue", "status": "resolved",
             "source": {"path": "workspace:conflict.yaml", "sha256": "e" * 64, "observed_at": NOW},
             "observed_at": NOW, "bet_refs": [], "relation_basis": "explicit_field",
             "facts": {"declared_status": "active", "lifecycle_state": "resolved"}},
            {"id": "issue:closed", "title": "Closed", "kind": "issue", "status": "resolved",
             "source": {"path": "workspace:closed.yaml", "sha256": "f" * 64, "observed_at": NOW},
             "observed_at": NOW, "bet_refs": [], "relation_basis": "explicit_field",
             "facts": {"declared_status": "closed", "lifecycle_state": "resolved"}}]
        result = p.build_strategy(raw, extra)
        kinds = {gap["kind"] for gap in result["trace"]["gaps"]}
        self.assertTrue({"source_observation_error", "model_contradiction", "issue_status_conflict",
                         "knowledge_projection_drift"} <= kinds)
        self.assertFalse(any(gap.get("entity_id") == "issue:closed" for gap in result["trace"]["gaps"]))
        proposal_text = json.dumps(result["proposals"], ensure_ascii=False)
        for marker in ("yaml_parse_error", "Ordering mismatch", "issue:conflict", "skills"):
            self.assertIn(marker, proposal_text)

    def test_missing_reference_wording_is_bounded_not_global(self):
        raw = snapshot()
        raw["portfolio"]["bet_records"][0]["depends_on"] = ["BET-OUTSIDE-SAMPLE"]
        result = p.build_strategy(raw, supplemental())
        gap = next(g for g in result["trace"]["gaps"] if g.get("entity_id") == "BET-OUTSIDE-SAMPLE")
        self.assertIn("bounded projection", gap["title"])

    def test_model_hash_drift_is_explicit_and_projection_does_not_mutate_inputs(self):
        raw, extra = snapshot(), supplemental()
        extra["model"] = {"schema": "strategy-model/v1", "macro": {"nodes": [], "edges": []},
                          "loops": [], "contradictions": [], "source_documents": {
                              "doc": {"document_id": "DOC-1", "path": "/library/doc.md", "sha256": "f" * 64}}}
        before_raw, before_extra = copy.deepcopy(raw), copy.deepcopy(extra)
        result = p.build_strategy(raw, extra)
        self.assertEqual(result["model"]["state"], "DRIFT")
        self.assertTrue(result["model"]["drift"])
        self.assertEqual(raw, before_raw)
        self.assertEqual(extra, before_extra)

    def test_proposals_are_deterministic_non_authoritative_and_private_text_is_dropped(self):
        extra = supplemental()
        extra["records"]["issues"] = [{"id": "issue:1", "title": "Visible", "kind": "issue",
            "status": "active", "source": {"path": "workspace:d.yaml", "sha256": "3" * 64, "observed_at": NOW},
            "observed_at": NOW, "bet_refs": [], "relation_basis": "explicit_field",
            "facts": {"severity": "high", "prompt": "SYNTHETIC_PRIVATE_PROMPT"}}]
        first = p.build_strategy(snapshot(), extra)
        second = p.build_strategy(snapshot(), extra)
        self.assertEqual(first["proposals"], second["proposals"])
        self.assertTrue(all(row["formal_bet_id"] is None and row["status"] == "review_candidate"
                            for row in first["proposals"]))
        encoded = json.dumps(first, ensure_ascii=False)
        self.assertNotIn("SYNTHETIC_PRIVATE_PROMPT", encoded)
        self.assertIn("no_automatic_write", encoded)

    def test_matching_declared_hash_without_observed_content_is_unprovable(self):
        raw, extra = snapshot(), supplemental()
        extra["documents"][0]["observation_scope"] = "registry_metadata_source_unavailable"
        extra["model"] = {"macro": {"nodes": [], "edges": []}, "loops": [], "contradictions": [],
                          "source_documents": {"doc": {"document_id": "DOC-1", "path": "/library/doc.md",
                                                          "sha256": "d" * 64}}}
        result = p.build_strategy(raw, extra)
        self.assertEqual(result["model"]["state"], "UNPROVABLE")
        self.assertEqual(result["model"]["drift"][0]["reason"], "source_document_content_unobserved")

    def test_all_213_document_sections_survive_projection(self):
        extra = supplemental()
        extra["documents"][0]["sections"] = [
            {"id": f"s-{index}", "title": f"Heading {index}", "level": 2, "line": index + 1}
            for index in range(213)]
        extra["documents"][0].update(sections_discovered=213, sections_truncated=0)
        result = p.build_strategy(snapshot(), extra)
        self.assertEqual(len(result["documents"][0]["sections"]), 213)
        self.assertEqual(sum(node["kind"] == "heading" for node in result["trace"]["nodes"]), 213)

    def test_spec_identity_includes_digest_and_version_and_unknown_packet_is_separate(self):
        raw = snapshot()
        raw["portfolio"]["bet_records"] = [
            {"id": "BET-1", "title": "One", "status": "active",
             "accepted_specifications": [{"spec_ref": "repo://same.md", "content_digest": "a" * 64,
                                             "spec_version": "1", "decision_ref": "decision://one"}]},
            {"id": "BET-2", "title": "Two", "status": "active",
             "accepted_specifications": [{"spec_ref": "repo://same.md", "content_digest": "b" * 64,
                                             "spec_version": "2", "decision_ref": "decision://two"}]},
        ]
        raw["portfolio"]["nonterminal"] = [{"id": "BET-1"}, {"id": "BET-2"}]
        extra = supplemental()
        extra["records"]["runs"] = [{"id": "run-unknown", "title": "run-unknown", "kind": "run",
            "status": "active", "source": {"path": "workspace:run.yaml", "sha256": "c" * 64,
                                               "observed_at": NOW}, "observed_at": NOW,
            "bet_refs": ["BET-1"], "relation_basis": "explicit_field",
            "facts": {"packet_id": "WP-U", "spec_ref": "repo://same.md", "spec_digest": None,
                      "spec_version": None}}]
        result = p.build_strategy(raw, extra)
        specs = [node for node in result["trace"]["nodes"] if node["kind"] == "spec"]
        self.assertEqual(len(specs), 3)
        identities = {(node["facts"].get("spec_ref"), node["facts"].get("content_digest"),
                       node["facts"].get("spec_version")) for node in specs}
        self.assertEqual(identities, {("repo://same.md", "a" * 64, "1"),
                                      ("repo://same.md", "b" * 64, "2"),
                                      ("repo://same.md", None, None)})
        unknown = next(node for node in specs if node["facts"].get("content_digest") is None)
        self.assertEqual(unknown["status"], "unproven_reference")
        packet = next(node for node in result["trace"]["nodes"] if node["kind"] == "work_packet")
        target = next(edge["to"] for edge in result["trace"]["edges"]
                      if edge["from"] == packet["id"] and edge["relation"] == "bound_to_spec")
        self.assertEqual(target, unknown["id"])

    def test_declared_weekly_count_and_rate_remain_unverified_without_human_verdict(self):
        raw = snapshot()
        raw["portfolio"]["objectives"][0]["key_results"].append(
            {"id": "KR-VALUE-WEEKLY-ADOPTION", "metric": "weekly_principal_accepted_suggestions",
             "status": "measured", "target": {"operator": "gte", "value": 4},
             "evidence_refs": ["receipt://weekly-kr"]})
        extra = supplemental()
        extra["metrics_observations"] = {"weekly_value": [{"week_iso": "2026-W36", "status": "measured",
            "weekly_adoption_rate": 0.5, "signals_count": 10, "accepted_by_principal": 5,
            "observed_at": NOW}]}
        result = p.build_strategy(raw, extra)
        count = next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption")
        rate = next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption_rate")
        maturity = next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption_maturity_count")
        self.assertIsNone(count["current"]); self.assertEqual(count["target"], 4)
        self.assertEqual(count["unit"], "accepted suggestions/week")
        self.assertIsNone(rate["current"]); self.assertEqual(rate["target"], 0.4)
        self.assertEqual(rate["unit"], "ratio")
        self.assertEqual(maturity["target"], 5)
        self.assertIn("receipt://weekly-kr", count["source_refs"])
        self.assertTrue(any("WHITEPAPER" in ref for ref in rate["source_refs"] + maturity["source_refs"]))
        self.assertEqual((count["facts"]["declared_accepted"], rate["facts"]["declared_rate"]), (5, 0.5))
        self.assertIn("HumanVerdict", count["missing_reason"])

    def test_weekly_count_target_is_null_without_applicable_canonical_kr(self):
        result = p.build_strategy(snapshot(), supplemental())
        count = next(m for m in result["metrics"] if m["id"] == "value:weekly_adoption")
        self.assertIsNone(count["target"])

    def test_duplicate_bet_is_excluded_and_references_to_it_are_ambiguous(self):
        raw = snapshot()
        raw["portfolio"]["bet_records"].append(copy.deepcopy(raw["portfolio"]["bet_records"][0]))
        raw["portfolio"]["bet_records"].append({"id": "BET-2", "title": "Child", "status": "active",
                                                   "depends_on": ["BET-1"]})
        raw["portfolio"]["nonterminal"].append({"id": "BET-2"})
        result = p.build_strategy(raw, supplemental())
        metric = next(m for m in result["metrics"] if m["id"] == "diagnostic:portfolio_structural_coverage")
        self.assertEqual((metric["numerator"], metric["denominator"]), (0, 2))
        self.assertLessEqual(metric["current"], 1.0)
        self.assertIn("duplicate_bet_id_ambiguous", metric["facts"]["exclusion_counts"])
        self.assertTrue(any(g["kind"] == "ambiguous_reference" and g.get("entity_id") == "BET-1"
                            for g in result["trace"]["gaps"]))
        child_id = next(n["id"] for n in result["trace"]["nodes"]
                        if n["kind"] == "bet" and n["facts"]["raw_id"] == "BET-2")
        self.assertFalse(any(edge["from"] == child_id and edge["relation"] == "depends_on"
                             for edge in result["trace"]["edges"]))

    def test_stale_portfolio_suppresses_kr_numbers_and_normalization(self):
        raw = snapshot()
        kr = raw["portfolio"]["objectives"][0]["key_results"][0]
        kr.update(current=0.8, observation_status="measured")
        kr["baseline"] = {"status": "measured", "value": 0.4}
        raw["source_states"] = {"portfolio": {"status": "STALE_UNAVAILABLE", "last_success_at": NOW,
                                                "error_class": "TimeoutExpired"}}
        result = p.build_strategy(raw, supplemental())
        metric = next(m for m in result["metrics"] if m["id"] == "kr:KR-1")
        self.assertEqual(metric["verdict"], "STALE")
        self.assertIsNone(metric["current"]); self.assertIsNone(metric["baseline"])
        self.assertIsNone(metric["target"]); self.assertIsNone(metric["normalization"]["score"])
        self.assertEqual(metric["facts"]["declared_current"], 0.8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
