"""Unit tests for live_server helper functions and projection logic."""

import hashlib
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from live_server import (
    safe_identifier,
    safe_timestamp,
    pending_publication_projection,
    ACTIONABLE_PUBLICATION_VERIFICATION,
    value_proof_readiness_payload,
)


class TestLiveServerSecurityAndHelpers(unittest.TestCase):

    def test_safe_identifier_valid(self):
        self.assertEqual(safe_identifier("workflow_1"), "workflow_1")
        self.assertEqual(safe_identifier("workflow-123.abc:v1"), "workflow-123.abc:v1")
        self.assertEqual(safe_identifier(42), "42")

    def test_safe_identifier_invalid_types_or_chars(self):
        self.assertIsNone(safe_identifier(None))
        self.assertIsNone(safe_identifier(True))
        self.assertIsNone(safe_identifier("../traversal"))
        self.assertIsNone(safe_identifier("id with spaces"))
        self.assertIsNone(safe_identifier("!invalid"))

    def test_safe_identifier_rejects_sensitive_tokens(self):
        self.assertIsNone(safe_identifier("ghp_1234567890abcdef"))
        self.assertIsNone(safe_identifier("bearer_token"))
        self.assertIsNone(safe_identifier("api_key_value"))
        self.assertIsNone(safe_identifier("password123"))

    def test_safe_timestamp_iso(self):
        record = {"timestamp": "2026-09-22T08:00:00Z"}
        ts = safe_timestamp(record)
        self.assertIsNotNone(ts)
        self.assertTrue(ts.startswith("2026-09-22T08:00:00"))

    def test_safe_timestamp_numeric(self):
        record = {"ts": 1790000000}
        ts = safe_timestamp(record)
        self.assertIsNotNone(ts)

    def test_safe_timestamp_invalid(self):
        self.assertIsNone(safe_timestamp({}))
        self.assertIsNone(safe_timestamp({"timestamp": "not-a-date"}))
        self.assertIsNone(safe_timestamp({"timestamp": True}))


class TestPendingPublicationProjection(unittest.TestCase):

    def test_empty_or_none(self):
        res = pending_publication_projection(None)
        self.assertFalse(res["available"])
        self.assertEqual(res["items"], [])

    def test_actionable_filtering(self):
        pending = {
            "schema": "test/v1",
            "items": [
                {
                    "id": "item-1",
                    "state": "READY",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                },
                {
                    "id": "item-2",
                    "state": "MERGED",
                    "verification": ACTIONABLE_PUBLICATION_VERIFICATION,
                },
                {
                    "id": "item-3",
                    "state": "OPEN",
                    "verification": "UNVERIFIED",
                },
            ],
        }
        res = pending_publication_projection(pending)
        self.assertTrue(res["available"])
        self.assertEqual(len(res["items"]), 1)
        self.assertEqual(res["items"][0]["id"], "item-1")
        self.assertEqual(res["terminal_items_count"], 1)
        self.assertEqual(res["invalid_items_count"], 1)


class TestLedgerBoundValueReadiness(unittest.TestCase):
    def test_legacy_thirty_of_thirty_is_advisory_only(self):
        snapshot = {
            "panel_value": {
                "state": "not_proven",
                "samples": {
                    "records": 30,
                    "qualifying": 30,
                    "accepted": 30,
                    "net_saved_seconds": 9999,
                },
                "advisory": {"samples": {"records": 30, "qualifying": 30}},
            },
            "personal_value_truth": {
                "available": True,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {
                        "total_episodes": 0,
                        "weekly_samples": [],
                        "gate_gaps": ["no_episodes_observed"],
                    },
                },
            },
            "value_evidence_validation": {"qualifying": 30, "v2_records": 30},
        }

        payload = value_proof_readiness_payload(snapshot)

        self.assertEqual(payload["schema_version"], "agent-value-proof-readiness/v3")
        self.assertEqual(payload["state"], "NOT_PROVEN")
        self.assertEqual(payload["samples"]["qualifying"], 0)
        self.assertEqual(payload["samples"]["accepted"], 0)
        self.assertEqual(payload["samples"]["net_saved_seconds"], 0)
        self.assertEqual(payload["samples"]["remaining"], 30)
        self.assertEqual(payload["advisory"]["validation"]["qualifying"], 30)

    def test_missing_ledger_truth_fails_closed(self):
        payload = value_proof_readiness_payload({
            "panel_value": {"state": "proven", "samples": {"qualifying": 30}}
        })

        self.assertEqual(payload["state"], "UNPROVABLE")
        self.assertEqual(payload["samples"]["qualifying"], 0)
        self.assertIn("ledger_value_truth_unavailable", payload["state_reason"])


if __name__ == "__main__":
    unittest.main()


class LiveServerContract(unittest.TestCase):
    """投影版本夹具 —— 供 test_revision_singleflight 复用。"""

    def write_projection_revision(
        self,
        *,
        revision_id="a" * 64,
        data=None,
        brief=None,
        generated_at=None,
        fresh_until=None,
    ):
        now = datetime.now(timezone.utc)
        generated_at = generated_at or now.isoformat().replace("+00:00", "Z")
        fresh_until = fresh_until or (now + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
        state_root = self.root / "projection-state"
        revision_root = state_root / "revisions" / revision_id
        revision_root.mkdir(parents=True, exist_ok=True)
        data_payload = dict(data or {"generation_id": revision_id})
        data_payload.setdefault(
            "recent_events",
            {
                "events": [{"ts": "2026-09-08T01:00:00Z", "event": "bound-event", "source": "test"}],
                "events_all": [{"ts": "2026-09-08T01:00:00Z", "event": "bound-event", "source": "test"}],
                "sources": [{"name": "test", "window_count": 1, "total_count": 1}],
            },
        )
        data_payload.setdefault(
            "personal_value_truth",
            {
                "available": True,
                "event_ledger_sha256": "4" * 64,
                "value_truth": {
                    "schema": "value-truth-snapshot/v1",
                    "status": "not_ready",
                    "truth_axes": {"personal_value": "not_ready"},
                    "metrics": {"total_episodes": 0, "weekly_samples": []},
                },
            },
        )
        brief_payload = dict(
            brief or {"generated_at": "2026-09-23T23:00:00Z"}
        )
        brief_authority = dict(
            brief_payload.get("authority")
            if isinstance(brief_payload.get("authority"), dict)
            else {}
        )
        brief_authority.setdefault(
            "value_proof_readiness",
            {
                "schema": "ledger-bound-value-proof-readiness/v1",
                "status": "NOT_PROVEN",
                "available": True,
                "source": "value-truth-snapshot/v1",
                "event_ledger_sha256": "4" * 64,
                "samples_total": 0,
                "qualifying_samples": 0,
                "target_samples": 30,
                "remaining_samples": 30,
                "qualifying_weeks": 0,
                "target_weeks": 4,
                "legacy_metrics_excluded": True,
            },
        )
        brief_payload["authority"] = brief_authority
        artifacts = {
            "page": ("index.html", b"<!doctype html><title>revision page</title>"),
            "data": (
                "data.json",
                json.dumps(data_payload).encode(),
            ),
            "agent_brief": (
                "agent-brief.json",
                json.dumps(brief_payload).encode(),
            ),
        }
        manifest_artifacts = {}
        for name, (filename, body) in artifacts.items():
            (revision_root / filename).write_bytes(body)
            manifest_artifacts[name] = {
                "filename": filename,
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        manifest = {
            "schema_version": "zhixing-projection-manifest/v1",
            "revision_id": revision_id,
            "generated_at": generated_at,
            "fresh_until": fresh_until,
            "producer": {
                "root_oid": "c" * 40,
                "root_tree_sha256": "8" * 64,
                "omo_gitlink_oid": "e" * 40,
                "ecos_gitlink_oid": "a" * 40,
                "collector_sha256": "d" * 64,
                "value_meter_sha256": "9" * 64,
                "process_identity": "sha256:" + "f" * 64,
            },
            "dashboard": {
                "code_oid": "b" * 40,
                "tree_sha256": "6" * 64,
                "code_bundle_sha256": self.mod.CODE_BUNDLE_SHA256,
            },
            "state_root": {
                "identity": "sha256:" + hashlib.sha256(
                    str(state_root.resolve()).encode("utf-8")
                ).hexdigest(),
            },
            "contracts": {
                "pointer": "zhixing-projection-pointer/v1",
                "manifest": "zhixing-projection-manifest/v1",
                "reader": "zhixing-dashboard-revision-reader/v1",
            },
            "source_hashes": {
                "claims_store_sha256": "1" * 64,
                "claims_high_water_sha256": "2" * 64,
                "claims_witness_sha256": "3" * 64,
                "event_ledger_sha256": "4" * 64,
            },
            "claims": {
                "sequence": 2,
                "last_receipt": "sha256:" + "5" * 64,
                "activation": "shadow-active",
                "effective_authority": "v1",
                "instruction_capable": False,
            },
            "artifacts": manifest_artifacts,
        }
        manifest_body = json.dumps(manifest, sort_keys=True).encode()
        (revision_root / "manifest.json").write_bytes(manifest_body)
        pointer = {
            "schema_version": "zhixing-projection-pointer/v1",
            "revision_id": revision_id,
            "manifest_sha256": hashlib.sha256(manifest_body).hexdigest(),
        }
        (state_root / "current-revision.json").write_text(
            json.dumps(pointer), encoding="utf-8"
        )
        return state_root, revision_root
