# Why do late orders attract fewer positive reviews?

## Interview walkthrough

I used the Olist Brazil historical dataset to investigate whether delivery performance and review ratings moved together. I compared customer delivery dates with promised dates, matched reviews to orders, then kept delivery and review denominators separate.

| Delivery group | Reviews | Four or five stars | Positive share |
|---|---:|---:|---:|
| On time | 89,944 | 74,334 | 82.64% |
| Late | 6,409 | 1,712 | 26.71% |

The gap was 55.93 percentage points. Orders without a valid delivery comparison are excluded. An order can have multiple reviews. The estimate describes reviewed orders and cannot establish causation.

## Show the investigation

1. Open Research lab and ask “How many late deliveries in ES category "bed bath table" first observed?” The scope shown in the result should include all three filters.
2. Open the ES link. Of 185 first observed orders, 183 have comparable delivery dates and 29 were late. The on-time rate was 84.15% against 93.23% overall. The comparison uses unrounded values.
3. Save a case asking whether delays cluster by month. Attach a filtered Excel export to your own notes. Investigate dispatch and carrier handoff timestamps before assigning responsibility.
4. Switch to the simulated account. Demonstrate routing under Support, document the evidence and proposed preventive action and verify the published file in Service portal. These are separate datasets.

## Technical judgement

The sentiment classifier used star ratings as training labels. Identical stripped, lowercased texts were kept together in the holdout split. The balanced accuracy of 92.8% on 7,306 comments measures agreement with those proxy labels. Inference counts include the training examples, three-star reviews and uncertain scores. No individual review text is included.

The historical forecast uses the last three monthly delivered-payment totals and a time index. For four rolling tests, previous month had mean absolute error R$37,228.10 compared with R$123,172.88 for ridge regression. I would use the simpler baseline and collect more observations before adopting the model. This retrospective analysis uses final delivery status, which may be unavailable at forecast time.

## Résumé project

**RetailIQ Pro | Python, Django, React, PostgreSQL, pandas, scikit-learn, Power BI**

- Analyzed 99,441 historical Olist orders and measured a 55.93 percentage-point difference in positive review rates between on-time and late deliveries.
- Built a customer support simulation with SLA alerts, root cause tracking, scheduled report publication and customer download records. Tested workflows on SQLite and PostgreSQL.
