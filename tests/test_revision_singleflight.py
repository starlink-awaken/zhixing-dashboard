"""Cache safety and bounded contention use private fixtures, never live state."""
import hashlib
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import live_server
import runtime_paths
import test_live_server as fixtures


class RevisionSingleflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.mod = live_server

    def revision(self, **kwargs):
        return fixtures.LiveServerContract.write_projection_revision(self, **kwargs)

    def code_fixture(self):
        root = self.root / "code"
        root.mkdir()
        for name in live_server._DASHBOARD_CODE_FILES:
            (root / name).write_bytes(b"fixture-original\n")
        for args in [("init", "-q"), ("config", "user.name", "fixture"),
                     ("config", "user.email", "fixture@example.invalid"),
                     ("add", "."), ("commit", "-qm", "fixture")]:
            subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)
        return root

    def test_bundle_ctime_invalidates_git_assume_unchanged_for_each_file(self):
        root = self.code_fixture()
        oid = live_server.resolve_dashboard_code_identity(root)["code_oid"]
        for name in live_server._DASHBOARD_CODE_FILES:
            with self.subTest(name=name):
                path = root / name
                subprocess.run(["git", "-C", str(root), "update-index", "--assume-unchanged", name], check=True)
                cache = live_server.DashboardCodeIdentityCache(code_root=root)
                cache.resolve(("revision", oid))
                before = path.stat()
                path.write_bytes(b"fixture-tampered\n")
                os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
                after = path.stat()
                self.assertEqual((before.st_ino, before.st_size, before.st_mtime_ns),
                                 (after.st_ino, after.st_size, after.st_mtime_ns))
                self.assertNotEqual(before.st_ctime_ns, after.st_ctime_ns)
                with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "CODE_DRIFT"):
                    cache.resolve(("revision", oid))
                self.assertIsNone(cache._identity)
                path.write_bytes(b"fixture-original\n")
                subprocess.run(["git", "-C", str(root), "update-index", "--no-assume-unchanged", name], check=True)

    def test_bundle_symlink_is_rejected_even_when_git_stat_is_suppressed(self):
        root = self.code_fixture()
        oid = live_server.resolve_dashboard_code_identity(root)["code_oid"]
        cache = live_server.DashboardCodeIdentityCache(code_root=root)
        cache.resolve(("revision", oid))
        target = root / "runtime_paths.py"
        outside = self.root / "outside.py"
        outside.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(outside)
        with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "CODE_DRIFT"):
            cache.resolve(("revision", oid))
        self.assertIsNone(cache._identity)

    def test_identity_nineteen_waiters_fail_closed_with_bounded_wait(self):
        cache = live_server.DashboardCodeIdentityCache()
        cache._identity = {"code_oid": "old"}
        cache._lock.acquire()
        try:
            with patch.object(live_server, "_IDENTITY_LOCK_TIMEOUT_SECONDS", 0.05):
                def worker(_):
                    start = time.monotonic()
                    with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "VALIDATION_BUSY"):
                        cache.resolve(("revision", "b" * 40))
                    return time.monotonic() - start
                with ThreadPoolExecutor(max_workers=19) as pool:
                    durations = list(pool.map(worker, range(19)))
        finally:
            cache._lock.release()
        self.assertLess(max(durations), 0.5)

    def test_store_nineteen_waiters_do_not_return_old_cached_success(self):
        state, _ = self.revision()
        store = runtime_paths.ProjectionRevisionStore(state)
        store.load()
        store._load_lock.acquire()
        try:
            with patch.object(runtime_paths, "_LOAD_LOCK_TIMEOUT_SECONDS", 0.05):
                def worker(_):
                    start = time.monotonic()
                    with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "VALIDATION_BUSY"):
                        store.load()
                    return time.monotonic() - start
                with ThreadPoolExecutor(max_workers=19) as pool:
                    durations = list(pool.map(worker, range(19)))
        finally:
            store._load_lock.release()
        self.assertLess(max(durations), 0.5)

    def rewrite_manifest(self, state, revision_root, change):
        manifest = revision_root / "manifest.json"
        obj = json.loads(manifest.read_bytes())
        change(obj)
        body = json.dumps(obj, sort_keys=True).encode()
        manifest.write_bytes(body)
        pointer = state / "current-revision.json"
        control = json.loads(pointer.read_bytes())
        control["manifest_sha256"] = hashlib.sha256(body).hexdigest()
        pointer.write_text(json.dumps(control))

    def test_cached_controls_clock_skew_and_corrupt_manifest_remain_fail_closed(self):
        state, revision_root = self.revision()
        store = runtime_paths.ProjectionRevisionStore(state)
        store.load()
        future = datetime.now(timezone.utc) + timedelta(minutes=5)
        self.rewrite_manifest(state, revision_root, lambda obj: obj.update(
            generated_at=future.isoformat(), fresh_until=(future + timedelta(minutes=10)).isoformat()))
        with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "MANIFEST_INVALID"):
            store.load()
        self.assertIsNone(store._artifact_cache)
        state, revision_root = self.revision()
        store.load()
        (revision_root / "manifest.json").write_text("{}")
        with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "MANIFEST_HASH_MISMATCH"):
            store.load()
        self.assertIsNone(store._artifact_cache)

    def test_cached_artifact_symlink_and_revision_escape_are_rejected(self):
        state, revision_root = self.revision()
        store = runtime_paths.ProjectionRevisionStore(state)
        store.load()
        target = revision_root / "data.json"
        outside = self.root / "outside.json"
        outside.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(outside)
        with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "ARTIFACT_UNAVAILABLE"):
            store.load()
        self.assertIsNone(store._artifact_cache)
        target.unlink()
        target.write_bytes(outside.read_bytes())
        moved = self.root / "outside-revision"
        revision_root.rename(moved)
        revision_root.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(runtime_paths.ProjectionStateError, "REVISION_UNAVAILABLE"):
            store.load()


if __name__ == "__main__":
    unittest.main()
