# CampaignLens user guide

## Load the data

Download the original Hillstrom CSV from the source linked in the README. Either
save it as `data/raw/hillstrom.csv` before starting Streamlit or use the upload
control in the sidebar. CampaignLens shows an actionable error if required
columns, experiment groups, or valid outcome values are missing. It never fills
missing observations or substitutes synthetic data.

## Review data quality

The **Data overview** tab reports customer rows, assigned-group counts, missing
cells, exact duplicate rows, and outcome ranges. Identical records remain in the
analysis because the source has no customer ID with which to prove duplication.

## Compare assigned groups

Open **Campaign comparison** and select a KPI. The table shows each group's
customer count, observed value, absolute lift, and relative lift against `No
E-Mail`. A blank relative lift means the control value is zero or that the row is
the control baseline.

Use the sidebar to filter available customer attributes. Filters affect the
comparison, breakdown, assistant data, and exported results. Clear filters if
the selected combination has no customers.

## Explore segments

Open **Segment breakdown**, select an available attribute such as
`history_segment`, `recency`, `newbie`, or `channel`, then choose a KPI. Always
read the displayed customer count before interpreting a narrow slice.

## Ask the assistant

The dashboard works without AI configuration. To enable the assistant, provide
`OPENAI_API_KEY` and `OPENAI_MODEL` in a local `.env` file and restart Streamlit.
The assistant can call only validated, read-only tools; it cannot execute SQL,
Python, or shell commands.

Example supported questions:

- Compare purchase rate for both email assignments with the control.
- Which assigned group has the largest visit-rate lift?
- Break down average spend per customer by channel.
- Summarize the data quality and assigned-group sizes.

Questions about opens, clicks, cost, ROI, or weekly trends receive an explanation
of the missing field rather than a fabricated result. Expand **Computed
evidence** beneath an answer to inspect the tool arguments and results.

## Export a report

The **Report** tab previews a Markdown report and offers both Markdown and KPI
CSV downloads. The export reflects active filters and contains group counts,
formulas, source attribution, and limitations. Copy the preview directly when a
download is not convenient.
