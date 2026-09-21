"""Catalog collector — reads catalog sources."""

from __future__ import annotations

from collectors.base import DataCollector
from collectors.registry import register
from catalog_sources import collect_catalog as collect_catalog_sources


@register("catalog", timeout=48)
class CatalogCollector(DataCollector):

    name = "catalog"

    def collect(self) -> dict:
        try:
            data = collect_catalog_sources()
            data["state"] = "OBSERVED"
            return data
        except Exception as exc:
            raise CollectionError("catalog", str(exc))

    def validate(self, data: dict) -> bool:
        return isinstance(data, dict) and "state" in data
