#!/usr/bin/env python3
"""Unit and integration tests for zhixing dashboard MCP server (mcp_server.py)."""
import json
import unittest
from pathlib import Path
import sys

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

import mcp_server


class TestZhixingMCPServer(unittest.TestCase):
    def test_tools_dict_complete(self):
        expected_tools = {
            "zhixing_get_panorama",
            "zhixing_query_entity",
            "zhixing_search_observatory",
            "zhixing_trace_lineage",
            "zhixing_get_value_summary",
            "zhixing_get_compliance_status",
            "zhixing_read_governed_document",
            "zhixing_submit_proposal",
            "zhixing_list_proposals",
            "zhixing_get_health_radar",
            "zhixing_ask_copilot",
            "zhixing_auto_heal",
            "zhixing_list_bos_services",
            "zhixing_get_tokenomics",
            "zhixing_get_swarm_topology",
        }
        self.assertEqual(set(mcp_server.TOOLS.keys()), expected_tools)

    def test_get_panorama(self):
        res = mcp_server.handle_get_panorama({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertEqual(data["version"], "V5.0")
        self.assertGreater(data["entities_known"], 5000)
        self.assertGreater(data["edges_known"], 6000)
        self.assertIn("live_loops", data)
        self.assertIn("sovereign_planes", data)

    def test_get_value_summary(self):
        res = mcp_server.handle_get_value_summary({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        summary = data["value_summary"]
        self.assertEqual(summary["total_net_saved_formatted"], "950.0 分钟")
        self.assertEqual(summary["adjudications_count"], 5)
        self.assertEqual(summary["adjudications_accepted"], 5)
        self.assertEqual(summary["adjudications_acceptance_rate"], "100.0%")
        self.assertEqual(summary["total_pr_delivered"], 152)
        self.assertEqual(summary["governance_violations_intercepted"], 336)

    def test_query_entity_prefixed(self):
        res = mcp_server.handle_query_entity({"entity_id": "bet:BET-Y1Q4-T7-03"})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertEqual(data["entity"]["id"], "bet:BET-Y1Q4-T7-03")
        self.assertEqual(data["entity"]["declared_status"], "done")

    def test_query_entity_unprefixed_fallback(self):
        res = mcp_server.handle_query_entity({"entity_id": "BET-Y1Q4-T7-03"})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertEqual(data["entity"]["id"], "bet:BET-Y1Q4-T7-03")

    def test_query_entity_scene_card(self):
        res = mcp_server.handle_query_entity({"entity_id": "inbox-to-decision"})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertEqual(data["entity"]["id"], "scene_card:inbox-to-decision")

    def test_search_observatory(self):
        res = mcp_server.handle_search_observatory({"q": "inbox-to-decision"})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertGreaterEqual(data["total_matches"], 1)

    def test_trace_lineage(self):
        res = mcp_server.handle_trace_lineage({"entity_id": "BET-Y1Q4-T7-03", "depth": 1})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("lineage_by_depth", data)
        self.assertIn("subgraph", data)

    def test_get_compliance_status(self):
        res = mcp_server.handle_get_compliance_status({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("active_controls", data)
        self.assertIn("governance_hard_stop_policy", data)

    def test_submit_and_list_proposals(self):
        submit_res = mcp_server.handle_submit_proposal({
            "agent_id": "test-agent",
            "proposal_type": "scene_card_promotion",
            "title": "测试场景卡提议",
            "description": "测试依据",
            "payload": {"scene_id": "test"}
        })
        self.assertFalse(submit_res.get("isError"))
        sub_data = json.loads(submit_res["content"][0]["text"])
        self.assertEqual(sub_data["status"], "submitted")
        prop_id = sub_data["proposal"]["id"]

        list_res = mcp_server.handle_list_proposals({"status": "pending"})
        self.assertFalse(list_res.get("isError"))
        list_data = json.loads(list_res["content"][0]["text"])
        self.assertGreaterEqual(list_data["total"], 1)

    def test_get_health_radar(self):
        res = mcp_server.handle_get_health_radar({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("overall_health_score", data)
        self.assertEqual(len(data["planes"]), 9)
        self.assertIn("drift_items", data)

    def test_ask_copilot(self):
        from unittest.mock import patch
        with patch("copilot_service.SovereignCopilot._call_aetherforge", return_value="这是测试副驾回答"):
            res = mcp_server.handle_ask_copilot({"query": "测试提问"})
            self.assertFalse(res.get("isError"))
            data = json.loads(res["content"][0]["text"])
            self.assertTrue(data.get("success"))
            self.assertEqual(data["reply"], "这是测试副驾回答")
            self.assertIn("references", data)



    def test_auto_heal_tool(self):
        res = mcp_server.handle_auto_heal({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn(data["status"], ("success", "noop"))

    def test_list_bos_services_tool(self):
        res = mcp_server.handle_list_bos_services({"limit": 20})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("services", data)
        self.assertGreaterEqual(len(data["services"]), 5)

    def test_get_tokenomics_tool(self):
        res = mcp_server.handle_get_tokenomics({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("summary", data)
        self.assertIn("cloud_parity_savings", data)

    def test_get_swarm_topology_tool(self):
        res = mcp_server.handle_get_swarm_topology({})
        self.assertFalse(res.get("isError"))
        data = json.loads(res["content"][0]["text"])
        self.assertIn("nodes", data)
        self.assertIn("links", data)

if __name__ == "__main__":
    unittest.main()
