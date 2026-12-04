"""Deterministic, UI-independent KPI calculations for CampaignLens."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import pandas as pd

GROUPS = ("Mens E-Mail", "Womens E-Mail", "No E-Mail")
CONTROL_GROUP = "No E-Mail"
METRICS = {
    "visit_rate": "Visit rate",
    "purchase_rate": "Purchase rate",
    "average_spend_per_customer": "Average spend per customer",
    "total_observed_spend": "Total observed spend",
}
FILTERABLE_ATTRIBUTES = ("history_segment", "recency", "newbie", "channel")


def apply_filters(frame: pd.DataFrame, filters: Mapping[str, object] | None = None) -> pd.DataFrame:
    """Apply equality/list filters limited to non-outcome columns."""
    result = frame
    for column, selected in (filters or {}).items():
        if column not in FILTERABLE_ATTRIBUTES or column not in frame.columns:
            raise ValueError(f"Unsupported filter: {column}")
        values = selected if isinstance(selected, (list, tuple, set)) else [selected]
        result = result[result[column].isin(values)]
    return result


def _validate_metric(metric: str) -> None:
    if metric not in METRICS:
        raise ValueError(f"Unsupported metric: {metric}. Choose one of {', '.join(METRICS)}.")


def _validate_groups(groups: Sequence[str]) -> None:
    invalid = set(groups) - set(GROUPS)
    if invalid:
        raise ValueError(f"Unsupported assigned group(s): {', '.join(sorted(invalid))}")


def group_kpis(frame: pd.DataFrame) -> pd.DataFrame:
    """Calculate every supported KPI using assigned customers as the denominator."""
    grouped = frame.groupby("segment", observed=True, sort=False)
    result = grouped.agg(
        customer_count=("segment", "size"),
        visits=("visit", "sum"),
        purchases=("conversion", "sum"),
        total_observed_spend=("spend", "sum"),
    ).reset_index()
    result["visit_rate"] = result["visits"] / result["customer_count"]
    result["purchase_rate"] = result["purchases"] / result["customer_count"]
    result["average_spend_per_customer"] = (
        result["total_observed_spend"] / result["customer_count"]
    )
    order = {group: index for index, group in enumerate(GROUPS)}
    result["_order"] = result["segment"].map(order)
    return result.sort_values("_order").drop(columns="_order").reset_index(drop=True)


def compare_groups(
    frame: pd.DataFrame,
    metric: str,
    groups: Sequence[str] = GROUPS,
    filters: Mapping[str, object] | None = None,
) -> pd.DataFrame:
    """Return group values and treatment lift from the no-email control."""
    _validate_metric(metric)
    _validate_groups(groups)
    filtered = apply_filters(frame, filters)
    kpis = group_kpis(filtered)
    result = kpis[kpis["segment"].isin(groups)][["segment", "customer_count", metric]].copy()
    control_rows = kpis[kpis["segment"] == CONTROL_GROUP]
    control_value = None if control_rows.empty else float(control_rows.iloc[0][metric])
    result["absolute_lift_vs_control"] = pd.NA
    result["relative_lift_vs_control"] = pd.NA
    for index, row in result.iterrows():
        if row["segment"] == CONTROL_GROUP or control_value is None:
            continue
        absolute = float(row[metric]) - control_value
        result.at[index, "absolute_lift_vs_control"] = absolute
        if control_value != 0:
            result.at[index, "relative_lift_vs_control"] = absolute / control_value
    return result


def breakdown_by_segment(
    frame: pd.DataFrame,
    metric: str,
    attribute: str,
    groups: Sequence[str] = GROUPS,
    filters: Mapping[str, object] | None = None,
) -> pd.DataFrame:
    """Calculate a supported KPI by an available customer attribute and group."""
    _validate_metric(metric)
    _validate_groups(groups)
    if attribute not in FILTERABLE_ATTRIBUTES or attribute not in frame.columns:
        raise ValueError(f"Unsupported or unavailable breakdown attribute: {attribute}")
    filtered = apply_filters(frame, filters)
    pieces: list[pd.DataFrame] = []
    for value, subset in filtered.groupby(attribute, observed=True, dropna=False, sort=True):
        comparison = compare_groups(subset, metric, groups)
        comparison.insert(0, attribute, value)
        pieces.append(comparison)
    if not pieces:
        return pd.DataFrame(columns=[attribute, "segment", "customer_count", metric])
    return pd.concat(pieces, ignore_index=True)
