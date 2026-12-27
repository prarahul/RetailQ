# Power BI Desktop handoff
For a quick start, download the XLSX in Reports and import MonthsData, StoresData, ProductsData and QualityData via Get Data → Excel. Each is an independent summary. Do not join these tables or add totals across them. Plot revenue against month as text sorted ascending. Use the batch id to plot accepted and rejected records.

For a PostgreSQL model, run analytics.sql against the Compose database as an analyst. For local Desktop access add a loopback port mapping under db in compose.yaml, e.g. ports: ["127.0.0.1:5440:5432"]. Connect to localhost:5440, database retailiq. Use Import mode, load iq_product, iq_month and iq_sla. Create a distinct client dimension from retail_client (id and name only). Connect id one-to-many to each client_id. Use single direction relationships. Hide client IDs and filter by name. This is an internal model. It has no customer row security.

Create these measures separately.

```dax
Sales INR = SUM(iq_product[rupees])
Units Sold = SUM(iq_product[units])
Average Price = DIVIDE([Sales INR], [Units Sold])
Brand Mix = DIVIDE([Sales INR], CALCULATE([Sales INR], REMOVEFILTERS(iq_product[brand_id])))
SLA Compliance = DIVIDE(SUM(iq_sla[on_time]), SUM(iq_sla[resolved_count]))
```

Format the last two as percentages. Use a brand bar chart with Brand Mix, a monthly line chart with iq_month revenue, and a support matrix with priority, overdue and SLA Compliance. Brand mix measures share within the filtered sales sample. There is no external market denominator. Brand and category IDs are synthetic groupings.
