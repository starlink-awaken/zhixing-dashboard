"""Schema definition for the dashboard data blob (D).

This is a lightweight runtime schema — not a formal JSON Schema,
but enough to validate that required fields exist and have the right shape.
"""

from __future__ import annotations

from typing import Any

# Schema for top-level D keys.
# Each entry: {"type": "dict"|"list", "required": [...], "fields": {...}}
# "fields" is recursive — it describes nested dict structure.
D_SCHEMA: dict[str, Any] = {
    "portfolio": {
        "type": "dict",
        "required": [],
        "fields": {
            "actual": int,
            "declared": int,
            "counts": {"done": int, "blocked": int, "in_progress": int, "candidate": int},
            "bet_records": list,
            "nonterminal": list,
        },
    },
    # Actions
    "next_actions": {"type": "list", "item_type": "dict"},
    "safety_boundaries": {"type": "list", "item_type": str},
    # Agents
    "live_agents": {"type": "list", "item_type": "dict"},
    "agents": {"type": "list", "item_type": "dict"},
    "current_team": {"type": "list", "item_type": "dict"},
    # Gates
    "gates": {"type": "list", "item_type": "dict"},
    "roadmap": {
        "type": "dict",
        "fields": {"gates": list, "milestones": list},
    },
    # Knowledge
    "knowledge_health": {
        "type": "dict",
        "fields": {"total": int, "freshness_pct": (int, float)},
    },
    "knowledge_growth": {"type": "dict"},
    "experience_network": {
        "type": "dict",
        "fields": {"total": int, "nodes": list},
    },
    "skill_inventory": {
        "type": "dict",
        "fields": {"total": int, "by_scope": dict, "skills": list},
    },
    "documents": {"type": "dict"},
    # System
    "metrics_kpi": {"type": "dict"},
    "source_states": {"type": "dict"},
    "live_sources": {"type": "dict"},
    "generated_at": {"type": "str"},
    "observed_at": {"type": "str"},
    "generation_id": {"type": "str"},
    # Scene
    "scene_cards": {"type": "dict"},
    "journey_executions": {"type": "dict"},
    "journeys": {"type": "dict", "fields": {"total": int, "journeys": list}},
    "connectors": {"type": "dict"},
    # Compute
    "compute": {
        "type": "dict",
        "fields": {"status": str, "model_count": int, "current_model_memory_gb": (int, float)},
    },
    # Strategic
    "strategic": {"type": "dict", "fields": {"cross_plane_mesh": dict}},
    # Agent visibility
    "agent_visibility": {
        "type": "dict",
        "fields": {
            "health": {"gates_passing": int, "gates_total": int},
            "next_actions": list,
            "authority": dict,
        },
    },
    # Agent brief (BET-Y2Q2-T8-03)
    "agent_brief": {
        "type": "dict",
        "fields": {
            "available": bool,
            "next_actions": list,
            "safety_boundaries": list,
        },
    },
    # Refresh
    "refresh": {"type": "dict", "fields": {"failed_sources": list, "local_server": dict}},
    # Catalog
    "catalog": {"type": "dict", "fields": {"counts": {"by_kind": dict}}},
    # MOF
    "mof_data": {"type": "dict"},
    # Topology
    "topology": {"type": "dict"},
    # Swarm
    "swarm_nodes": {"type": "dict"},
    # Events
    "panel_events": {"type": "dict"},
    "recent_events": {"type": "dict"},
    # Value loop
    "value_loop": {"type": "dict"},
    "loop_vitality": {"type": "dict"},
    "autoloop_traces": {"type": "dict"},
    "anomaly_events": {"type": "dict"},
    # Resident
    "resident": {"type": "dict", "fields": {"agents": list, "sentinels": dict}},
    # Reference cell
    "reference_cell": {"type": "dict"},
    # Environment
    "environment_evidence": {"type": "dict"},
}


def _check_type(value: Any, expected: type | tuple[type, ...]) -> bool:
    """Check that value matches the expected type."""
    return isinstance(value, expected)


def validate_data(data: dict, schema: dict[str, Any] | None = None) -> list[str]:
    """Validate data against the schema. Returns list of error messages."""
    schema = schema or D_SCHEMA
    errors: list[str] = []

    for key, spec in schema.items():
        if key not in data:
            # Key missing — not necessarily an error (some are optional)
            continue

        value = data[key]
        expected_type = spec.get("type")

        if expected_type == "dict":
            if not isinstance(value, dict):
                errors.append(f"{key}: expected dict, got {type(value).__name__}")
            else:
                # Check required sub-fields
                for req in spec.get("required", []):
                    if req not in value:
                        errors.append(f"{key}.{req}: missing required field")
                # Recurse into nested fields
                nested = spec.get("fields", {})
                if nested:
                    for field_key, field_type in nested.items():
                        if field_key in value:
                            if isinstance(field_type, dict):
                                # Nested dict spec
                                if not isinstance(value[field_key], dict):
                                    errors.append(f"{key}.{field_key}: expected dict")
                            elif isinstance(field_type, (type, tuple)):
                                if not _check_type(value[field_key], field_type):
                                    errors.append(
                                        f"{key}.{field_key}: expected {field_type.__name__ if isinstance(field_type, type) else 'or'.join(t.__name__ for t in field_type)}, got {type(value[field_key]).__name__}"
                                    )
        elif expected_type == "list":
            if not isinstance(value, list):
                errors.append(f"{key}: expected list, got {type(value).__name__}")
        elif expected_type == "str":
            if not isinstance(value, str):
                errors.append(f"{key}: expected str, got {type(value).__name__}")

    return errors
