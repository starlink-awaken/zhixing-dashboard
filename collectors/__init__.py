"""Data collectors for the Zhixing dashboard.

Each collector is responsible for gathering data from a specific source
(filesystem, API, subprocess) and returning a validated dict.
"""

from collectors.base import DataCollector, CollectionError
from collectors.registry import COLLECTORS, CollectorRegistry, get_registry

__all__ = [
    "DataCollector",
    "CollectionError",
    "COLLECTORS",
    "CollectorRegistry",
    "get_registry",
]
