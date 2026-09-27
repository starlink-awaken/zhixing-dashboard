"""End-to-end accessibility test suite for all dashboard panels and endpoints.

Verifies that:
1. Every panel referenced in ZHIXING_NAV_GROUPS has a corresponding DOM container.
2. Every sidebar link has a valid anchor destination (zero dead links).
3. The ecosystem capability map container exists and is properly structured.
"""

import os
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_HTML = REPO_ROOT / "template.html"


class TestPanelAccessibility(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.html_content = TEMPLATE_HTML.read_text(encoding="utf-8")

    def test_core_panels_presence(self):
        """All critical panels must have real HTML sections in template.html."""
        expected_static_panels = [
            "orient", "ledger", "next", "arch", "topology", "mof-grid",
            "atlas", "capabilities", "trace", "learning",
            "loops", "scene-system", "value", "metrics",
            "swarm", "logs", "gov", "health", "know", "knowledge-memory",
            "skills-inventory", "ecosystem-map", "panorama"
        ]
        for pid in expected_static_panels:
            pattern = rf'id=[\"\x27]{pid}[\"\x27]'
            self.assertTrue(
                bool(re.search(pattern, self.html_content)),
                f"Required panel section with id='{pid}' is missing in template.html"
            )

    def test_sidebar_href_anchors_have_destinations(self):
        """Every href="#..." in sidebar navigation must point to an existing section id."""
        # Find all anchors in sidebar
        nav_match = re.search(r'<nav[^>]*>([\s\S]*?)</nav>', self.html_content)
        self.assertIsNotNone(nav_match, "Sidebar <nav> must exist")
        nav_html = nav_match.group(1)

        hrefs = re.findall(r'href=[\"\x27]#([^\"\x27]+)[\"\x27]', nav_html)
        self.assertGreater(len(hrefs), 15, "Should have more than 15 navigation links")

        # Exclude personal & workbench (dynamically created by JS at runtime)
        dynamic_panels = {"personal", "workbench"}

        for target_id in hrefs:
            if target_id in dynamic_panels:
                continue
            pattern = rf'id=[\"\x27]{re.escape(target_id)}[\"\x27]'
            self.assertTrue(
                bool(re.search(pattern, self.html_content)),
                f"Dead link detected: href='#{target_id}' has no matching id='{target_id}' in template.html"
            )

    def test_ecosystem_map_container_ready(self):
        """Ecosystem capability map section must be present with standard headers."""
        self.assertIn('id="ecosystem-map"', self.html_content)
        self.assertIn('title-ecosystem-map', self.html_content)


if __name__ == "__main__":
    unittest.main()
