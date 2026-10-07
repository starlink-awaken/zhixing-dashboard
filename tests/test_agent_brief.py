import hashlib
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from collectors.agent_brief import AgentBriefCollector
from collectors.base import CollectionError


def test_name_and_schema():
    collector = AgentBriefCollector()
    assert collector.name == "agent_brief"
    assert collector.validate({"agent_visibility": {}, "next_actions": [], "safety_boundaries": []})
    assert not collector.validate({"agent_visibility": {}, "next_actions": "not a list"})
    assert not collector.validate("not a dict")


def test_missing_bound_revision_rejects_instead_of_reading_workspace():
    with patch("runtime_paths.ProjectionRevisionStore") as store:
        store.return_value.load.side_effect = ValueError("binding missing")
        with pytest.raises(CollectionError, match="binding missing"):
            AgentBriefCollector().collect()
        store.return_value.load.assert_called_once_with(require_fresh=True)


def test_bound_previous_brief_keeps_real_clock_and_digest():
    body = json.dumps({"schema": "panorama-agent-brief/v1", "available": True,
        "health": {"gates_passing": 10, "gates_total": 12},
        "next_actions": [{"id": "step-1"}], "safety_boundaries": ["boundary-1"],
        "generated_at": "2026-09-22T08:00:00Z"}).encode()
    revision = SimpleNamespace(artifact_bodies={"agent_brief": body}, revision_id="bound-1", producer_root_oid="a"*40)
    with patch("runtime_paths.ProjectionRevisionStore") as store:
        store.return_value.load.return_value = revision
        data = AgentBriefCollector().collect()
    assert data["available"] and data["agent_visibility"]["gates_passing"] == 10
    assert data["observed_at"] == "2026-09-22T08:00:00Z"
    assert data["sha256"] == hashlib.sha256(body).hexdigest()
    assert data["source"] == "projection://bound-1/agent_brief"
    assert data["current_action_authority"] is False
    assert data["proof_scope"] == "previous-bound-publication-advisory-only"


@pytest.mark.parametrize("body", [b"invalid json {", b'{"schema":"other"}'])
def test_bound_brief_rejects_invalid_json_or_schema(body):
    revision = SimpleNamespace(artifact_bodies={"agent_brief": body})
    with patch("runtime_paths.ProjectionRevisionStore") as store:
        store.return_value.load.return_value = revision
        with pytest.raises(CollectionError):
            AgentBriefCollector().collect()
