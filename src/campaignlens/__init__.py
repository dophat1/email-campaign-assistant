"""CampaignLens data validation, KPI calculations, and assistant tools."""

from .data import DataValidationError, load_and_validate
from .metrics import GROUPS, METRICS, breakdown_by_segment, compare_groups, group_kpis

__all__ = [
    "DataValidationError",
    "GROUPS",
    "METRICS",
    "breakdown_by_segment",
    "compare_groups",
    "group_kpis",
    "load_and_validate",
]
