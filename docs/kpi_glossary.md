# CampaignLens KPI glossary

All denominators use the customer rows remaining after the selected filters.
The experiment groups describe assignment, not confirmed email receipt or
engagement.

| KPI | Formula | Denominator / interpretation |
| --- | --- | --- |
| Customer count | Count of rows in the assigned group | Assigned customers |
| Visit rate | `sum(visit) / customer count` | All assigned customers, where `visit = 1` is a post-campaign website visit |
| Purchase rate | `sum(conversion) / customer count` | All assigned customers, where `conversion = 1` is a post-campaign purchase |
| Average spend per customer | `sum(spend) / customer count` | All assigned customers, including customers with zero spend |
| Total observed spend | `sum(spend)` | Post-campaign spending observed in the group; not profit |
| Absolute lift | `treatment metric - control metric` | Difference from `No E-Mail`, in the metric's native unit |
| Relative lift | `(treatment metric - control metric) / control metric` | Percentage difference from `No E-Mail` |

Relative lift is undefined when the control metric is zero. CampaignLens shows
an empty value rather than dividing by zero. The control row itself has no lift
value because it is the baseline.

## Treatment and control

`Mens E-Mail` and `Womens E-Mail` are treatment assignments. `No E-Mail` is the
control assignment. Random assignment makes their unadjusted observed outcomes
useful for experimental comparison, but CampaignLens does not add uncertainty
estimates and does not claim the result generalizes beyond this historical
sample. Breakdowns show their group sizes because narrow slices may be small.

## Unsupported metrics

CampaignLens does not calculate the following because required fields are absent:

- Open rate: no delivery or open field.
- Click-through rate: no click or delivered-email field.
- Cost per acquisition: no campaign or media cost field.
- ROAS or ROI: no cost field, and spend is revenue-like customer spending rather
  than profit.
- Weekly trends: no dates or repeated periods; outcomes cover one two-week window.
