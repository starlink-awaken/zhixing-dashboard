"""Collectors must resolve workspace verifier scripts by absolute path.

The managed release checkout carries `collectors/` but **no `bin/gac/`** — that
lives in the workspace checkout. A bare relative path therefore never resolves,
and the collector reports FAIL every round.

Measured 2026-10-21: `reference_cell` had `last_success_at: null` — never once
succeeded. `ruflo` had the same bug (fixed locally in 3be136b, never pushed).
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collectors._script_paths import resolve_script

REL = "bin/gac/reference-cell-dl-verify.py"
CANDIDATE = str(Path.home()) + "/Workspace/bin/gac/reference-cell-dl-verify.py"


class ResolveScriptTests(unittest.TestCase):
    def test_env_root_wins(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {}, clear=False):
                for key in ("OMOSTATION_STATE_ROOT", "PANORAMA_ROOT", "WORKSPACE", "PANORAMA_CODE_ROOT"):
                    os.environ.pop(key, None)
                os.environ["PANORAMA_ROOT"] = tmp
                target = Path(tmp) / REL
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("#!/bin/sh\n", encoding="utf-8")
                self.assertEqual(resolve_script(REL), str(target))

    def test_falls_back_to_candidates(self) -> None:
        for key in ("OMOSTATION_STATE_ROOT", "PANORAMA_ROOT", "WORKSPACE", "PANORAMA_CODE_ROOT"):
            os.environ.pop(key, None)
        if not Path(CANDIDATE).is_file():
            self.skipTest("workspace verifier not present on this host")
        self.assertEqual(resolve_script(REL, CANDIDATE), CANDIDATE)

    def test_unresolved_stays_relative_so_failure_is_visible(self) -> None:
        for key in ("OMOSTATION_STATE_ROOT", "PANORAMA_ROOT", "WORKSPACE", "PANORAMA_CODE_ROOT"):
            os.environ.pop(key, None)
        self.assertEqual(resolve_script("bin/gac/definitely-not-here.py"), "bin/gac/definitely-not-here.py")


class CollectorPathContractTests(unittest.TestCase):
    """两个采集器都必须用解析后的绝对路径, 而不是裸相对路径。"""

    def _assert_absolute(self, module_name: str) -> None:
        import importlib

        source = (Path(__file__).resolve().parents[1] / "collectors" / f"{module_name}.py").read_text()
        self.assertIn("resolve_script(", source, f"{module_name} 未走 resolve_script")
        self.assertNotIn(
            '["python3", "-B", "bin/gac/', source,
            f"{module_name} 仍在用裸相对路径 —— 在 release 检出里永不解析",
        )

    def test_reference_cell_uses_absolute_path(self) -> None:
        self._assert_absolute("reference_cell")

    def test_ruflo_uses_absolute_path(self) -> None:
        self._assert_absolute("ruflo")


if __name__ == "__main__":
    unittest.main()
