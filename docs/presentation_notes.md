# Simple presentation notes

These notes are intentionally written in plain language so the project is easy
to explain in an interview or company presentation.

## 30-second introduction

> I built CampaignLens as a small Python and Streamlit project. It uses a real
> public email experiment with two email groups and one no-email control group.
> The app checks the data, calculates a few understandable KPIs, lets the user
> filter the results, and optionally lets an AI assistant explain the calculated
> numbers. I kept the calculations outside the AI so the model cannot invent the
> results.

## The technical flow

```text
CSV file
   ↓
data.py checks columns and values
   ↓
metrics.py calculates group results
   ↓
app.py shows tables, charts, and filters
   ↓
agent.py lets AI read the same calculated results
```

There are four main Python files:

1. `data.py` reads the CSV with pandas. It checks that important columns exist,
   that the three campaign groups are correct, and that visit and conversion are
   only zero or one.
2. `metrics.py` contains normal Python functions for every calculation. It does
   not know anything about Streamlit or AI, which makes it easier to test.
3. `app.py` is the user interface. It calls the data and metric functions and
   displays their output.
4. `agent.py` is optional. It sends a question to the OpenAI Responses API. The
   AI can call only three safe, read-only functions and cannot run arbitrary code.

## The formulas I should know

- Visit rate = customers who visited / all customers in the assigned group.
- Purchase rate = customers who purchased / all customers in the assigned group.
- Average spend per customer = total spend / all customers in the assigned group.
- Absolute lift = email-group result minus no-email result.
- Relative lift = absolute lift divided by the no-email result.

Example without using dataset results: if a treatment rate were 12% and the
control rate were 10%, absolute lift would be 2 percentage points and relative
lift would be 20%. This is only an explanation of the formula, not a result from
the project.

## Why there is a control group

Some customers may visit or buy even when they receive no email. The `No E-Mail`
group gives us a baseline. Comparing an email group only with zero would give the
email too much credit.

## Why I did not calculate opens, clicks, or ROI

The CSV has visit, conversion, and spend outcomes, but it does not have email
open, click, delivery, or campaign-cost columns. Calculating those KPIs would
require making up information. Spend is also not the same as profit.

## Why the AI does not calculate the numbers

Language models can make calculation mistakes or invent an answer. In this
project, ordinary Python functions calculate the numbers first. The AI receives
only a small list of tools:

- compare groups;
- create a segment breakdown;
- summarize the dataset.

The tool arguments are checked in Python. The model cannot execute Python, SQL,
or terminal commands. This lets me use AI for explanation while keeping the
numbers reproducible.

## A simple demo order

1. Open the **Data** tab and show the row and group counts.
2. Open **Compare groups**, choose visit rate, and explain the denominator.
3. Open **Breakdowns**, choose channel, and point out the customer counts.
4. Explain that **Ask AI** is optional and needs an API key.
5. Open **Export** and show that the report contains formulas and limitations.

## Questions I may be asked

**Why Streamlit?**

It is a simple way to turn pandas analysis into an interactive web app without
building a separate frontend.

**Why keep calculations in another file?**

It separates the business logic from the interface. I can test the formulas
without opening Streamlit.

**Why keep duplicate rows?**

The data has no customer ID. Two identical rows could still represent two real
customers, so deleting them would be an unsupported assumption.

**Is this proof that the email caused every purchase?**

No. I compare randomly assigned groups and report their observed differences.
The app does not claim that every individual purchase was caused by email or
that the historical result will be the same for another company.

**What would I add next?**

Confidence intervals or significance tests, better experiment diagnostics, and
deployment. I would only add open, click, or ROI metrics if the required source
fields became available.
