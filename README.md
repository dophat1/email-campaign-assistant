# Email campaign asssitant

Email campaign asssitant is a project made with Python, pandas, and
Streamlit. It compares the `Mens E-Mail`, `Womens E-Mail`, and `No E-Mail`
groups in Kevin Hillstrom's public email experiment.

The main idea is simple: load a CSV, check it, calculate the same KPIs for each
group, and compare the two email groups with the no-email group.

## What it includes

- CSV checks for required columns, valid groups, and valid outcomes.
- Normal Python functions for visit rate, purchase rate, average spend, total
  spend, and lift from the control group.
- Filters and breakdowns for available customer attributes.
- An optional AI assistant. Python calculates the numbers; the AI explains them.
- Markdown and CSV report exports with formulas, source, and limitations.

## Setup

Python 3.11 or newer is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

When the app is deployed, it tries to load the original CSV directly from the
publisher. If that download is unavailable, the user can upload the file in the
sidebar. For local work, download the original CSV from the
[publisher's file link](http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv)
and save it as `data/raw/hillstrom.csv`. If the direct download fails, open the
[publisher description](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html)
and follow its challenge-data link.

The raw CSV is ignored by Git and must not be committed or redistributed. The
source does not state a formal license; check the publisher's terms before reuse.

Run the app:

```powershell
streamlit run app.py
```

The KPI dashboard works without an API key. To enable the assistant, copy
`.env.example` to `.env` and set both variables:

```text
OPENAI_API_KEY=your-key
OPENAI_MODEL=a-responses-api-model-you-can-access
```

Never commit `.env` or paste a key into the application source.

## Project structure

```text
app.py                       Streamlit interface
src/campaignlens/data.py     Reads and checks the CSV
src/campaignlens/metrics.py  Calculates the KPIs
src/campaignlens/agent.py    Optional AI question answering
scripts/profile_data.py      Reproducible local dataset profile
docs/                        Data dictionary, KPI glossary, and user guide
tests/                       Data and metric unit tests
```

## Data source and interpretation

The Hillstrom dataset contains 64,000 customers randomly assigned to two email
groups or a no-email control, with website visit, purchase conversion, and
customer spend observed over the following two weeks. `segment` is assignment;
it does not indicate delivery, an open, or a click.

Source: Kevin Hillstrom, [MineThatData E-Mail Analytics and Data Mining
Challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html).

## Limitations

- This is one historical experiment, not a time series or weekly report.
- The data has no delivery, open, click, media-cost, or campaign-cost fields.
  It cannot support open rate, CTR, CPA, ROAS, or ROI.
- Spend is observed customer spending, not profit.
- Exact duplicate records are retained because there is no customer identifier.
- Segment breakdowns are descriptive; small groups should be interpreted with
  their displayed customer counts.
- The app reports observed differences and does not add confidence intervals or
  claim generalizability beyond the source experiment.

For a company or interview demo, start with the
[simple presentation notes](docs/presentation_notes.md). The
[user guide](docs/user_guide.md), [KPI glossary](docs/kpi_glossary.md), and
[data dictionary](docs/data_dictionary.md) contain more detail.

## Screenshot

No screenshot is committed yet. Run the app locally to view the dashboard.
