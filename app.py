"""CampaignLens Streamlit application."""

from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from campaignlens.agent import AssistantConfigurationError, CampaignAssistant  # noqa: E402
from campaignlens.data import (  # noqa: E402
    DataValidationError,
    KNOWN_ATTRIBUTES,
    download_original_csv,
    load_and_validate,
)
from campaignlens.metrics import GROUPS, METRICS, apply_filters, breakdown_by_segment, compare_groups, group_kpis  # noqa: E402

load_dotenv(ROOT / ".env")
LOCAL_DATA = ROOT / "data" / "raw" / "hillstrom.csv"
SOURCE_URL = "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
CSV_URL = "http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"


@st.cache_data(show_spinner=False)
def get_publisher_csv() -> bytes:
    """Cache the download so Streamlit does not fetch it on every rerun."""
    return download_original_csv()

st.set_page_config(page_title="CampaignLens", page_icon="📨", layout="wide")

st.title("CampaignLens")
st.caption("A small student project for comparing email campaign groups")
st.write(
    "This app compares three groups from the Hillstrom email experiment: "
    "Mens E-Mail, Womens E-Mail, and No E-Mail."
)
st.info(
    "Important: the data tells us which email group a customer was assigned to. "
    "It does not tell us whether the customer opened or clicked an email."
)
st.markdown(f"[Dataset description]({SOURCE_URL})")

with st.expander("How this project works"):
    st.write(
        "1. Pandas reads and checks the CSV file.\n"
        "2. Python functions calculate the KPIs.\n"
        "3. Streamlit displays tables, filters, and charts.\n"
        "4. The optional AI assistant can only read results from those KPI functions."
    )

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload the original Hillstrom CSV", type="csv")
    download_error = None
    if uploaded is not None:
        st.success("Using uploaded CSV for this session")
        source = uploaded
    elif LOCAL_DATA.exists():
        st.success("Using data/raw/hillstrom.csv")
        source = LOCAL_DATA
    else:
        try:
            with st.spinner("Loading the original Hillstrom dataset…"):
                source = BytesIO(get_publisher_csv())
            st.success("Using the original dataset from the publisher")
        except DataValidationError as exc:
            source = None
            download_error = str(exc)
            st.warning(download_error)
            st.link_button("Download the original CSV", CSV_URL)

if source is None:
    st.warning("No dataset is loaded. Upload the publisher's original CSV to continue.")
    st.stop()

try:
    frame, profile = load_and_validate(source)
except DataValidationError as exc:
    st.error(str(exc))
    st.stop()

available_attributes = [column for column in KNOWN_ATTRIBUTES if column in frame.columns]
filters: dict[str, list[object]] = {}
with st.sidebar:
    st.header("Filters")
    for column in available_attributes:
        options = sorted(frame[column].dropna().unique().tolist(), key=str)
        chosen = st.multiselect(column.replace("_", " ").title(), options)
        if chosen:
            filters[column] = chosen
    st.caption("The selected filters are also used in the report and AI tab.")

filtered = apply_filters(frame, filters)
if filtered.empty:
    st.warning("The current filters leave no customers. Change or clear a filter.")
    st.stop()

overview_tab, comparison_tab, breakdown_tab, assistant_tab, report_tab = st.tabs(
    ["1. Data", "2. Compare groups", "3. Breakdowns", "4. Ask AI", "5. Export"]
)

with overview_tab:
    st.subheader("What is in the dataset?")
    cols = st.columns(4)
    cols[0].metric("Customer rows", f"{profile.row_count:,}")
    cols[1].metric("Assigned groups", len(profile.group_counts))
    cols[2].metric("Missing cells", f"{sum(profile.missing_values.values()):,}")
    cols[3].metric("Exact duplicate rows", f"{profile.duplicate_rows:,}")
    st.caption("I keep duplicate-looking rows because the file has no customer ID, so I cannot prove they are mistakes.")
    counts = pd.DataFrame({"Assigned group": profile.group_counts.keys(), "Customers": profile.group_counts.values()})
    st.bar_chart(counts.set_index("Assigned group"), horizontal=True, color="#3d648c")
    with st.expander("Quality details"):
        quality = pd.DataFrame({"Missing values": profile.missing_values})
        st.dataframe(quality, width="stretch")
        st.write("Outcome ranges:", profile.outcome_ranges)
        changed = {old: new for old, new in profile.column_mapping.items() if old != new}
        st.write("Normalized headings:", changed or "Source headings already use normalized names.")

def format_table(table: pd.DataFrame, metric: str) -> pd.io.formats.style.Styler:
    formats: dict[str, str] = {"customer_count": "{:,.0f}", "absolute_lift_vs_control": "{:+.4f}", "relative_lift_vs_control": "{:+.1%}"}
    formats[metric] = "{:.2%}" if metric.endswith("rate") else "${:,.2f}"
    return table.style.format(formats, na_rep="—")

with comparison_tab:
    st.subheader("Compare the three assigned groups")

    # Show the main business metrics together before the detailed comparison.
    summary_kpis = group_kpis(filtered).set_index("segment")
    st.markdown("#### Important metric graphs")
    st.caption("Each bar represents the result for one assigned group after applying the sidebar filters.")

    rate_left, rate_right = st.columns(2)
    with rate_left:
        st.write("**Visit rate**")
        st.bar_chart(summary_kpis[["visit_rate"]], color="#4C78A8")
        st.caption("Customers who visited ÷ customers in the group")
    with rate_right:
        st.write("**Purchase rate**")
        st.bar_chart(summary_kpis[["purchase_rate"]], color="#F58518")
        st.caption("Customers who purchased ÷ customers in the group")

    spend_left, spend_right = st.columns(2)
    with spend_left:
        st.write("**Average spend per customer**")
        st.bar_chart(summary_kpis[["average_spend_per_customer"]], color="#54A24B")
        st.caption("Total observed spend ÷ customers in the group")
    with spend_right:
        st.write("**Total observed spend**")
        st.bar_chart(summary_kpis[["total_observed_spend"]], color="#B279A2")
        st.caption("Total spending observed during the two-week period")

    st.divider()
    st.markdown("#### Detailed comparison and lift")
    metric = st.selectbox("Choose a KPI", METRICS.keys(), format_func=METRICS.get, key="comparison_metric")
    comparison = compare_groups(frame, metric, GROUPS, filters)
    st.dataframe(format_table(comparison, metric), width="stretch", hide_index=True)
    chart = comparison.set_index("segment")[[metric]].rename(columns={metric: METRICS[metric]})
    st.bar_chart(chart, color="#3d648c")
    st.caption(
        "The customer count is the denominator. Lift compares an email group with the No E-Mail group. "
        "If the control value is zero, relative lift cannot be calculated."
    )

with breakdown_tab:
    st.subheader("Look at smaller customer groups")
    if not available_attributes:
        st.info("No supported breakdown attributes are present in this file.")
    else:
        attribute = st.selectbox("Customer attribute", available_attributes, format_func=lambda x: x.replace("_", " ").title())
        breakdown_metric = st.selectbox("KPI", METRICS.keys(), format_func=METRICS.get, key="breakdown_metric")
        breakdown = breakdown_by_segment(frame, breakdown_metric, attribute, GROUPS, filters)
        st.dataframe(format_table(breakdown, breakdown_metric), width="stretch", hide_index=True)
        st.caption("Always check the customer count. A result from a small group is less reliable.")

with assistant_tab:
    st.subheader("Ask a question about the results")
    st.caption("Example: “Compare purchase rate for both email groups with the control group.”")
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("OPENAI_MODEL"):
        st.info("AI is optional. Add OPENAI_API_KEY and OPENAI_MODEL to .env and restart the app to enable it.")
    question = st.text_input("Ask about supported KPIs", placeholder="Which assigned group had the largest visit-rate lift?")
    if st.button("Ask", disabled=not question):
        try:
            with st.spinner("Calculating evidence and drafting the answer…"):
                answer, evidence = CampaignAssistant(filtered, profile).answer(question)
            st.markdown(answer)
            with st.expander("Numbers used for this answer"):
                st.json(evidence)
        except AssistantConfigurationError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"The assistant could not complete the request: {exc}")

def build_report() -> tuple[str, pd.DataFrame]:
    kpis = group_kpis(filtered)
    lines = [
        "# CampaignLens observed-results report", "",
        f"Customers after filters: **{len(filtered):,}**. Filters: `{filters or 'None'}`.", "",
        "## Assigned-group results", "",
        kpis.to_markdown(index=False), "",
        "## Formulas", "",
        "- Visit rate = visits / assigned customers.",
        "- Purchase rate = purchases / assigned customers.",
        "- Average spend per customer = observed spend / assigned customers (including zero spend).",
        "- Total observed spend = sum of post-campaign spend.",
        "- Absolute lift = treatment metric − No E-Mail metric.",
        "- Relative lift = absolute lift / No E-Mail metric; undefined when control is zero.", "",
        "## Source and limitations", "",
        f"Source: {SOURCE_URL}",
        "This is one historical, two-week experiment. Assignment is not an open or click. The file has no delivery, cost, profit, or time-series fields; it cannot support open rate, CTR, CPA, ROAS, ROI, or weekly trends.",
        "The publisher does not state a formal license; check the source terms before reuse.",
    ]
    return "\n".join(lines), kpis

with report_tab:
    st.subheader("Download the results")
    report_markdown, report_csv = build_report()
    st.code(report_markdown, language="markdown")
    left, right = st.columns(2)
    left.download_button("Download Markdown", report_markdown, "campaignlens_report.md", "text/markdown")
    right.download_button("Download KPI CSV", report_csv.to_csv(index=False), "campaignlens_kpis.csv", "text/csv")
