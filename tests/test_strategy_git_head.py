"""Git HEAD provenance must survive Git packed refs."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategy_sources import BoundedReader, _git_head


class GitHeadPackedRefTests(unittest.TestCase):
    def test_symbolic_head_resolves_packed_ref(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            git_dir = root / ".git"
            (git_dir / "refs/heads").mkdir(parents=True)
            sha = "a" * 40
            (git_dir / "HEAD").write_text("ref: refs/heads/test\n", encoding="ascii")
            (git_dir / "packed-refs").write_text(
                f"{sha} refs/heads/test\n", encoding="ascii"
            )
            reader = BoundedReader({"workspace": root}, "2026-09-22T00:00:00+00:00")
            result = _git_head(reader)
            self.assertEqual(result["sha"], sha)
            self.assertEqual(result["ref"], "refs/heads/test")
            self.assertEqual(result["source"]["path"], "workspace:.git/packed-refs")


if __name__ == "__main__":
    unittest.main()
