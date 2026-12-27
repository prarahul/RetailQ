# Editable report
 
Five report pages are included. The Olist page uses one filterable table. Each of the remaining pages contains three independent study charts. Cross-filtering between those chart tables is intentionally disabled. The manual procedure below is for Olist only.


Open RetailIQ.pbip in Power BI Desktop and choose Refresh. The semantic model contains the aggregate CSV in compressed form, so moving the folder does not change its source. Keep the two sibling project folders together. Save a copy as PBIX from Desktop if needed. No credentials or raw order identifiers are included. Run refresh.py only on a separate copy if you customized visuals, as it regenerates the project. The procedure below is a manual alternative.

# Reproduce the dashboard in Power BI Desktop

1. Create a blank query. Open Advanced Editor, replace its contents with Olist.pq and update FilePath if needed. Name the query Olist and apply changes.
2. Add each formula in Measures.dax individually as a new measure. Format the two rates and Overall on time as percentages with two decimals. Gap pp uses a decimal number.
3. Use MonthStart, State, Category and Buyer type as slicers. Plot MonthStart by Total payments and display Total orders, On time rate, Late deliveries, Positive review rate and Gap pp on cards.
4. Check 99,441 orders and BRL 16,008,872.12 across all dates. Select ES, bed bath table and First observed order for 185 orders and 29 late deliveries. Overall on time should retain the date window.
5. After replacing source aggregates, regenerate the CSV from the RetailIQ parent folder with .\.venv\Scripts\python.exe .\RetailIQ_Local\PowerBI\refresh.py and refresh the Power BI model.

One row represents a month, state, basket category and buyer type. Sum Orders instead of counting rows. Payments include freight and all order statuses. Review scores are independent of support surveys. The file contains historical aggregates only. Source https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
