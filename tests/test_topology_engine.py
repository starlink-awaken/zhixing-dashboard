#!/usr/bin/env python3
"""Unit tests for TopologyEngine."""
import unittest
from topology_engine import TopologyEngine

class TestTopologyEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TopologyEngine()

    def test_overview(self):
        overview = self.engine.get_overview()
        self.assertEqual(overview["workspace_architecture"], "5+4+1+1")
        self.assertEqual(overview["ecos_version"], "v6")
        self.assertGreaterEqual(overview["total_projects"], 16)
        self.assertGreaterEqual(overview["total_submodules"], 16)
        self.assertGreaterEqual(overview["total_bos_services"], 200)
        self.assertGreaterEqual(overview["total_mcp_tools"], 100)
        self.assertGreaterEqual(overview["total_cli_commands"], 20)
        
        layers = overview["layers"]
        for l in ("L0", "L1", "L2", "L3", "L4", "I0", "M0", "X"):
            self.assertIn(l, layers)
            self.assertIn("name", layers[l])
            self.assertIn("role", layers[l])

    def test_graph(self):
        graph = self.engine.get_graph()
        self.assertIn("nodes", graph)
        self.assertIn("edges", graph)
        self.assertIn("layers", graph)
        
        node_ids = {n["id"] for n in graph["nodes"]}
        self.assertIn("cockpit", node_ids)
        self.assertIn("agora", node_ids)
        self.assertIn("omo", node_ids)
        self.assertIn("ecos", node_ids)
        self.assertIn("kairon", node_ids)
        self.assertIn("omlxc", node_ids)

        for edge in graph["edges"]:
            self.assertIn(edge["source"], node_ids)
            self.assertIn(edge["target"], node_ids)
            self.assertTrue(len(edge.get("label", "")) > 0)

        # Test layer filter
        l2_graph = self.engine.get_graph(layer="L2")
        for n in l2_graph["nodes"]:
            self.assertEqual(n["layer"], "L2")

    def test_projects(self):
        all_projs = self.engine.get_projects()
        self.assertGreaterEqual(len(all_projs), 16)

        # Check kairon has subpackages
        kairon = next((p for p in all_projs if p["id"] == "kairon"), None)
        self.assertIsNotNone(kairon)
        self.assertEqual(len(kairon["subpackages"]), 16)

        # Check agora has ports and bos_services
        agora = next((p for p in all_projs if p["id"] == "agora"), None)
        self.assertIsNotNone(agora)
        ports = [p["port"] for p in agora["interfaces"]["ports"]]
        self.assertIn(7422, ports)
        self.assertIn(7431, ports)

        # Check filtering
        l3_projs = self.engine.get_projects(layer="L3")
        self.assertTrue(all(p["layer"] == "L3" for p in l3_projs))
        self.assertTrue(any(p["id"] == "cockpit" for p in l3_projs))

        query_projs = self.engine.get_projects(query="8090")
        self.assertTrue(any(p["id"] == "cockpit" for p in query_projs))

    def test_interfaces(self):
        ifaces = self.engine.get_interfaces()
        self.assertIn("summary", ifaces)
        summary = ifaces["summary"]
        self.assertGreater(summary["cli_count"], 10)
        self.assertGreater(summary["mcp_count"], 5)
        self.assertGreater(summary["port_count"], 3)
        self.assertGreater(summary["bos_count"], 50)

        # Query filter
        q_ifaces = self.engine.get_interfaces(query="search")
        self.assertGreater(len(q_ifaces["cli"]) + len(q_ifaces["bos"]), 0)

        # Category filter
        cli_only = self.engine.get_interfaces(category="cli")
        self.assertIn("cli", cli_only)
        self.assertNotIn("mcp", cli_only)

    def test_sentinel(self):
        sentinel = self.engine.get_sentinel_status()
        self.assertIn("submodules", sentinel)
        self.assertIn("submodules_summary", sentinel)
        self.assertIn("ports", sentinel)
        self.assertIn("ports_summary", sentinel)
        self.assertEqual(sentinel["submodules_summary"]["total"], 16)
        self.assertIn(sentinel["submodules_summary"]["overall_state"], ["ALL_ALIGNED", "DRIFT_DETECTED"])
        self.assertGreater(sentinel["ports_summary"]["listening"], 0)

    def test_callchains(self):
        chains = self.engine.get_callchains()
        self.assertEqual(len(chains), 4)
        chain_ids = {c["id"] for c in chains}
        self.assertIn("chain_agora_bos", chain_ids)
        self.assertIn("chain_aetherforge_infer", chain_ids)
        self.assertIn("chain_kos_memory", chain_ids)
        self.assertIn("chain_omo_gac", chain_ids)

        for c in chains:
            self.assertIn("steps", c)
            self.assertGreaterEqual(len(c["steps"]), 5)
            self.assertIn("latency_ms", c)
            self.assertIn("layers_involved", c)
            self.assertIn("doc_ref", c)
            for st in c["steps"]:
                self.assertIn("step", st)
                self.assertIn("actor", st)
                self.assertIn("layer", st)
                self.assertIn("contract", st)

    def test_workspace_agents(self):
        ag = self.engine.get_workspace_agents()
        self.assertIn("total_worktrees", ag)
        self.assertIn("collisions_count", ag)
        self.assertIn("collisions", ag)
        self.assertIn("layer_heatmap", ag)
        self.assertIn("project_heatmap", ag)
        self.assertGreaterEqual(ag["total_worktrees"], 30)
        self.assertGreaterEqual(ag["total_claims"], 0)
        
        # Check collision details
        if ag["collisions_count"] > 0:
            top_col = ag["collisions"][0]
            self.assertIn("project_id", top_col)
            self.assertIn("conflicting_agents", top_col)
            self.assertIn("recommendation", top_col)
            self.assertGreaterEqual(top_col["worktrees_count"], 2)

if __name__ == "__main__":
    unittest.main()
