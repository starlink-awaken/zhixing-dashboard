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
            "counts": {"done": int, "blocked": int},
        },
    },
    "next_actions": {"type": "list", "item_type": "dict"},
    "safety_boundaries": {"type": "list", "item_type": str},
    "agent_visibility": {
        "type": "dict",
        "fields": {
            "health": {"gates_passing": int, "gates_total": int},
            "next_actions": list,
        },
    },
    "knowledge_health": {
        "type": "dict",
        "required": [],
        "fields": {"total": int, "freshness_pct": (int, float)},
    },
    "scene_cards": {"type": "dict", "required": []},
    "source_states": {"type": "dict", "required": []},
    "gates": {"type": "list", "item_type": "dict"},
    "live_agents": {"type": "list", "item_type": "dict"},
    "metrics_kpi": {"type": "dict", "required": []},
    "strategic": {"type": "dict", "required": []},
    "documents": {"type": "list", "item_type": "dict"},
    "generated_at": {"type": "str"},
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
