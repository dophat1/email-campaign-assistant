# Hillstrom dataset: data dictionary and profile

## Source and scope

CampaignLens uses Kevin Hillstrom's **MineThatData E-Mail Analytics and Data
Mining Challenge** dataset. The source describes 64,000 customers who had
purchased in the prior 12 months and were randomly assigned in roughly equal
thirds to a men's email, a women's email, or no email. Outcomes were observed
for two weeks after the campaign.

- Description: <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>
- Original CSV: <http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv>

The source does not state a formal data license. The raw CSV is intentionally
excluded from Git and must not be redistributed from this repository. Users
should download it from the publisher and check the source terms themselves.

## Observed schema

The local CSV contains 64,000 rows and the 12 fields described by the source.
Names below use the lowercase column names observed in the CSV.

| Field | Type | Meaning |
| --- | --- | --- |
| `recency` | integer | Months since the customer's last purchase (1–12). |
| `history_segment` | text | Band for prior-year customer spend, from `$0 - $100` through `$1,000 +`. |
| `history` | decimal | Actual customer spend in the prior year (29.99–3,345.93). |
| `mens` | binary integer | 1 if the customer bought men's merchandise in the prior year. |
| `womens` | binary integer | 1 if the customer bought women's merchandise in the prior year. |
| `zip_code` | text | Geographic classification. Observed values are `Urban`, `Rural`, and the source-data spelling `Surburban`. |
| `newbie` | binary integer | 1 for a new customer in the prior 12 months. |
| `channel` | text | Prior-year purchasing channel: `Phone`, `Web`, or `Multichannel`. |
| `segment` | text | Randomly assigned experimental group: `Mens E-Mail`, `Womens E-Mail`, or `No E-Mail`. |
| `visit` | binary integer | 1 if the customer visited the website in the following two weeks. |
| `conversion` | binary integer | 1 if the customer purchased in the following two weeks. |
| `spend` | decimal | Customer spend in the following two weeks (0–499). |

## Profile checks

- Rows: 64,000.
- Missing values: none in any observed field.
- Assigned groups: 21,307 `Mens E-Mail`; 21,387 `Womens E-Mail`; 21,306 `No E-Mail`.
- `visit` and `conversion` contain only 0 and 1.
- `spend` is nonnegative and ranges from 0 to 499.
- Exact duplicate rows: 6,562. There is no customer identifier, so identical
  records may represent distinct customers. CampaignLens retains them rather
  than assuming they are accidental duplicates.
- The observed names, categories, and ranges agree with the publisher's
  description, except that the CSV spells `Suburban` as `Surburban`.

The profile can be reproduced after activating the virtual environment:

```powershell
python scripts/profile_data.py
```

## Important limitations

- `segment` records assignment, not confirmed email delivery, opens, or clicks.
- The data has no open, click, advertising-cost, or campaign-cost fields, so it
  cannot support open rate, click-through rate, CPA, or ROAS calculations.
- Outcomes cover one two-week post-campaign period; the data is not a time
  series and cannot support weekly trend claims.
- Random assignment supports unadjusted treatment-versus-control comparisons,
  but the file supplies no customer ID, delivery diagnostics, confidence
  intervals, or evidence about generalizability beyond this historical sample.
- `spend` includes zeros for non-purchasers. Average spend per customer must use
  all assigned customers as its denominator.
- Segment-level breakdowns can become small and should be interpreted with
  their customer counts visible.
