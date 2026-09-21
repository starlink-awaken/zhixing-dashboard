"""Strategy collector — reads strategy projection data."""

from __future__ import annotations

from collectors.base import DataCollector
from collectors.registry import register
from strategy_sources import collect_strategy_sources


@register("strategy", timeout=120)
class StrategyCollector(DataCollector):

    name = "strategy"

    def collect(self) -> dict:
        try:
            data = collect_strategy_sources()
            data["state"] = "OBSERVED"
            return data
        except Exception as exc:
            raise CollectionError("strategy", str(exc))

    def validate(self, data: dict) -> bool:
        return isinstance(data, dict) and isinstance(data.get("source_states"), list)
