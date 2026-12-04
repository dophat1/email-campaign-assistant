import pandas as pd
import pytest

from campaignlens.metrics import breakdown_by_segment, compare_groups, group_kpis


@pytest.fixture
def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "segment": ["Mens E-Mail", "Mens E-Mail", "Womens E-Mail", "No E-Mail", "No E-Mail"],
            "visit": [1, 0, 1, 0, 0],
            "conversion": [1, 0, 0, 0, 0],
            "spend": [10.0, 0.0, 0.0, 0.0, 0.0],
            "channel": ["Web", "Phone", "Web", "Web", "Phone"],
        }
    )


def test_group_kpis_use_all_assigned_customers(frame: pd.DataFrame) -> None:
    rows = group_kpis(frame).set_index("segment")
    assert rows.loc["Mens E-Mail", "visit_rate"] == 0.5
    assert rows.loc["Mens E-Mail", "average_spend_per_customer"] == 5.0
    assert rows.loc["No E-Mail", "customer_count"] == 2


def test_zero_control_relative_lift_is_undefined(frame: pd.DataFrame) -> None:
    rows = compare_groups(frame, "visit_rate").set_index("segment")
    assert rows.loc["Mens E-Mail", "absolute_lift_vs_control"] == 0.5
    assert pd.isna(rows.loc["Mens E-Mail", "relative_lift_vs_control"])


def test_breakdown_preserves_group_sizes(frame: pd.DataFrame) -> None:
    rows = breakdown_by_segment(frame, "purchase_rate", "channel")
    web_mens = rows[(rows["channel"] == "Web") & (rows["segment"] == "Mens E-Mail")].iloc[0]
    assert web_mens["customer_count"] == 1
    assert web_mens["purchase_rate"] == 1.0
