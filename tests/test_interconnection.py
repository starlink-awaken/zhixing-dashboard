"""Unit tests for Strategic Horizons, Universal Entity Cross-Linking, and Pulse Glow."""

import json
import os
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent


class TestInterconnectionContracts(unittest.TestCase):

    def setUp(self):
        self.template_path = REPO_ROOT / "template.html"
        self.ui_ext_path = REPO_ROOT / "ui_extensions.js"
        self.assertTrue(self.template_path.exists(), "template.html must exist")
        self.assertTrue(self.ui_ext_path.exists(), "ui_extensions.js must exist")
        self.template_content = self.template_path.read_text(encoding="utf-8")
        self.ui_ext_content = self.ui_ext_path.read_text(encoding="utf-8")

    def test_pulse_glow_css_present(self):
        """Verify that pulse glow animation and classes are declared in template.html."""
        self.assertIn("@keyframes pulseGlowRing", self.template_content)
        self.assertIn(".target-pulse-highlight", self.template_content)
        self.assertIn("animation:pulseGlowRing 2.2s", self.template_content)

    def test_entity_mesh_chip_css_present(self):
        """Verify entity-mesh-chip styles and kind modifiers are declared."""
        self.assertIn(".entity-mesh-chip", self.template_content)
        self.assertIn(".entity-mesh-chip.chip-bet", self.template_content)
        self.assertIn(".entity-mesh-chip.chip-scene", self.template_content)
        self.assertIn(".entity-mesh-chip.chip-agent", self.template_content)
        self.assertIn(".entity-mesh-chip.chip-gate", self.template_content)
        self.assertIn(".entity-mesh-chip.chip-decision", self.template_content)

    def test_value_loop_pipeline_bar_present(self):
        """Verify the 5-step value loop pipeline bar is integrated in #orient."""
        self.assertIn("value-loop-pipeline-bar", self.template_content)
        self.assertIn("外部感知 (Signal)", self.template_content)
        self.assertIn("意图决策 (Decision)", self.template_content)
        self.assertIn("蜂群执行 (Swarm)", self.template_content)
        self.assertIn("主权裁决 (Verdict)", self.template_content)
        self.assertIn("价值结算 (Value)", self.template_content)
        self.assertIn("crossLinkEntity", self.template_content)

    def test_strategic_horizons_definition_and_completeness(self):
        """Verify ZHIXING_STRATEGIC_HORIZONS groups exactly all 25 panels declared in ZHIXING_NAV_LABELS."""
        # 1. Extract canonical panels from ZHIXING_NAV_LABELS
        labels_match = re.search(r"window\.ZHIXING_NAV_LABELS\s*=\s*\{([\s\S]*?)\};", self.ui_ext_content)
        self.assertIsNotNone(labels_match, "ZHIXING_NAV_LABELS must be present in ui_extensions.js")
        canonical_panels = set(re.findall(r"['\"]([a-z0-9-]+)['\"]\s*:", labels_match.group(1)))
        self.assertEqual(len(canonical_panels), 25, f"Expected 25 panels, found {len(canonical_panels)}: {canonical_panels}")

        # 2. Extract horizons from ZHIXING_STRATEGIC_HORIZONS
        horizons_match = re.search(r"window\.ZHIXING_STRATEGIC_HORIZONS\s*=\s*\[([\s\S]*?)\];", self.ui_ext_content)
        self.assertIsNotNone(horizons_match, "ZHIXING_STRATEGIC_HORIZONS must be present in ui_extensions.js")
        
        # Find all subPanels lists
        subpanels_matches = re.findall(r"subPanels:\s*\[([\s\S]*?)\]", horizons_match.group(1))
        horizon_panels = set()
        for sp in subpanels_matches:
            items = re.findall(r"['\"]([a-z0-9-]+)['\"]", sp)
            horizon_panels.update(items)

        # 3. Assert exact match
        missing = canonical_panels - horizon_panels
        extra = horizon_panels - canonical_panels
        self.assertEqual(missing, set(), f"Panels missing from ZHIXING_STRATEGIC_HORIZONS: {missing}")
        self.assertEqual(extra, set(), f"Unexpected extra panels in ZHIXING_STRATEGIC_HORIZONS: {extra}")
        self.assertEqual(len(horizon_panels), 25, "All 25 panels must be partitioned across 5 horizons")

    def test_cross_link_entity_routing_logic(self):
        """Verify crossLinkEntity implementation covers all core entity types."""
        self.assertIn("window.crossLinkEntity = function(kind, id, options)", self.ui_ext_content)
        for entity_type in ["bet", "scene", "agent", "gate", "rule", "decision", "panel"]:
            self.assertIn(f"case '{entity_type}':", self.ui_ext_content, f"Missing case for entity type: {entity_type}")

    def test_horizon_dock_and_collapsible_sidebar(self):
        """Verify Pillar 1: Horizon Dock and Collapsible Semantic Sidebar structure and controllers."""
        # Topline dock bar
        self.assertIn('id="horizon-dock-bar"', self.template_content)
        self.assertIn('btn-dock-all', self.template_content)
        self.assertIn('btn-dock-h-sovereign', self.template_content)
        self.assertIn('btn-dock-h-strategy', self.template_content)
        self.assertIn('btn-dock-h-scenes', self.template_content)
        self.assertIn('btn-dock-h-swarm', self.template_content)
        self.assertIn('btn-dock-h-governance', self.template_content)
        # Sidebar groups
        self.assertIn('nav-horizon-group', self.template_content)
        self.assertIn('data-horizon="h-sovereign"', self.template_content)
        self.assertIn('data-horizon="h-strategy"', self.template_content)
        self.assertIn('data-horizon="h-scenes"', self.template_content)
        self.assertIn('data-horizon="h-swarm"', self.template_content)
        self.assertIn('data-horizon="h-governance"', self.template_content)
        # JS controller
        self.assertIn("window.switchHorizonFilter = function(horizonId)", self.ui_ext_content)

    def test_contextual_flyout_inspector_contracts(self):
        """Verify Pillar 2: Universal Contextual Flyout Inspector DOM and controller."""
        self.assertIn('id="contextual-inspector-modal"', self.template_content)
        self.assertIn('class="contextual-inspector-drawer"', self.template_content)
        self.assertIn('id="inspector-entity-title"', self.template_content)
        self.assertIn('id="inspector-drawer-body"', self.template_content)
        # JS functions
        self.assertIn("window.openEntityInspector = function(kind, id)", self.ui_ext_content)
        self.assertIn("window.closeEntityInspector = function()", self.ui_ext_content)
        self.assertIn("window.jumpToFullEntity = function()", self.ui_ext_content)

    def test_sovereign_briefing_and_proof_anchoring_contracts(self):
        """Verify Pillar 3 & 4: Sovereign Briefing Modal and Proof Anchoring."""
        self.assertIn('id="sovereign-briefing-modal"', self.template_content)
        self.assertIn('id="briefing-modal-body"', self.template_content)
        # JS functions
        self.assertIn("window.openSovereignBriefing = function()", self.ui_ext_content)
        self.assertIn("window.closeSovereignBriefing = function()", self.ui_ext_content)
        self.assertIn("window.copyBriefingMarkdown = function()", self.ui_ext_content)
        self.assertIn("window.copyStandardReceiptYaml = function(decisionId)", self.ui_ext_content)


if __name__ == "__main__":
    unittest.main()
