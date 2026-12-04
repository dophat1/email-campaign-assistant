"""CampaignLens Streamlit application."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from campaignlens.agent import AssistantConfigurationError, CampaignAssistant  # noqa: E402
from campaignlens.data import DataValidationError, KNOWN_ATTRIBUTES, load_and_validate  # noqa: E402
from campaignlens.metrics import GROUPS, METRICS, apply_filters, breakdown_by_segment, compare_groups, group_kpis  # noqa: E402

load_dotenv(ROOT / ".env")
LOCAL_DATA = ROOT / "data" / "raw" / "hillstrom.csv"
SOURCE_URL = "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
CSV_URL = "http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"

st.set_page_config(page_title="CampaignLens", page_icon="📨", layout="wide")
st.markdown("""
<style>
  .block-container {max-width: 1240px; padding-top: 2rem;}
  [data-testid="stMetric"] {background:#f7f8fa; border:1px solid #e6e8ec; padding:1rem; border-radius:.6rem;}
  .caveat {border-left:4px solid #536d8f; padding:.7rem 1rem; background:#f4f7fb; margin:.8rem 0 1.2rem;}
</style>
""", unsafe_allow_html=True)

st.title("CampaignLens")
st.caption("Email campaign KPI & incrementality assistant")
st.write(
    "Compare customer outcomes for the Mens E-Mail, Womens E-Mail, and No E-Mail assigned groups "
    "in Kevin Hillstrom's MineThatData experiment."
)
st.markdown(
    f'<div class="caveat"><b>Data caveat:</b> assignment does not prove delivery, an open, or a click. '
    f'These are observed two-week outcomes, not profit or ROI. <a href="{SOURCE_URL}">Publisher description</a>.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload the original Hillstrom CSV", type="csv")
    if LOCAL_DATA.exists() and uploaded is None:
        st.success("Using data/raw/hillstrom.csv")
        source = LOCAL_DATA
    elif uploaded is not None:
        st.success("Using uploaded CSV for this session")
        source = uploaded
    else:
        source = None
        st.info("Download the original CSV and save it as data/raw/hillstrom.csv, or upload it above.")
        st.link_button("Open original CSV", CSV_URL)

if source is None:
    st.warning("No dataset is loaded. Add the publisher's original CSV to begin; CampaignLens never substitutes sample data.")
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
    st.caption("Filters apply to comparisons, breakdowns, and exports. The quality profile describes the full file.")

filtered = apply_filters(frame, filters)
if filtered.empty:
    st.warning("The current filters leave no customers. Change or clear a filter.")
    st.stop()

overview_tab, comparison_tab, breakdown_tab, assistant_tab, report_tab = st.tabs(
    ["Data overview", "Campaign comparison", "Segment breakdown", "Assistant", "Report"]
)

with overview_tab:
    st.subheader("Data overview")
    cols = st.columns(4)
    cols[0].metric("Customer rows", f"{profile.row_count:,}")
    cols[1].metric("Assigned groups", len(profile.group_counts))
    cols[2].metric("Missing cells", f"{sum(profile.missing_values.values()):,}")
    cols[3].metric("Exact duplicate rows", f"{profile.duplicate_rows:,}")
    st.caption("Exact duplicates are retained: the source has no customer ID, so identical records may be different customers.")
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
    st.subheader("Campaign comparison")
    metric = st.selectbox("KPI", METRICS.keys(), format_func=METRICS.get, key="comparison_metric")
    comparison = compare_groups(frame, metric, GROUPS, filters)
    st.dataframe(format_table(comparison, metric), width="stretch", hide_index=True)
    chart = comparison.set_index("segment")[[metric]].rename(columns={metric: METRICS[metric]})
    st.bar_chart(chart, color="#3d648c")
    st.caption(
        "Rates and average spend use all customers in each assigned group as the denominator. "
        "Relative lift is undefined when the control value is zero; the control row has no lift value."
    )

with breakdown_tab:
    st.subheader("Segment breakdown")
    if not available_attributes:
        st.info("No supported breakdown attributes are present in this file.")
    else:
        attribute = st.selectbox("Customer attribute", available_attributes, format_func=lambda x: x.replace("_", " ").title())
        breakdown_metric = st.selectbox("KPI", METRICS.keys(), format_func=METRICS.get, key="breakdown_metric")
        breakdown = breakdown_by_segment(frame, breakdown_metric, attribute, GROUPS, filters)
        st.dataframe(format_table(breakdown, breakdown_metric), width="stretch", hide_index=True)
        st.caption("Customer counts are shown so small slices remain visible. Interpret small groups cautiously.")

with assistant_tab:
    st.subheader("Evidence-backed assistant")
    st.caption("Try: “Compare purchase rate for both email groups with control” or “Break down visit rate by channel.”")
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("OPENAI_MODEL"):
        st.info("AI is optional. Add OPENAI_API_KEY and OPENAI_MODEL to .env and restart the app to enable it.")
    question = st.text_input("Ask about supported KPIs", placeholder="Which assigned group had the largest visit-rate lift?")
    if st.button("Ask", disabled=not question):
        try:
            with st.spinner("Calculating evidence and drafting the answer…"):
                answer, evidence = CampaignAssistant(filtered, profile).answer(question)
            st.markdown(answer)
            with st.expander("Computed evidence"):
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
    st.subheader("Export report")
    report_markdown, report_csv = build_report()
    st.code(report_markdown, language="markdown")
    left, right = st.columns(2)
    left.download_button("Download Markdown", report_markdown, "campaignlens_report.md", "text/markdown")
    right.download_button("Download KPI CSV", report_csv.to_csv(index=False), "campaignlens_kpis.csv", "text/csv")
