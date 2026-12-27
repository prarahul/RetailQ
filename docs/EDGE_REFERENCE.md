# RetailIQ Edge

Open **Research lab** and choose **Dataset** in the top bar. Sales analytics, Retail datasets and Research records follow the selection. The app remembers your most recent dataset in the signed-in session. A direct URL containing a source can switch it. Selection applies to historical data only. Changing the source clears incompatible filters. Lab figures use the full study, while Sales analytics exports use the current filters.

![Walmart Research lab](docs/walmart.png)

| Study | Question to try | Interpretation |
| --- | --- | --- |
| Olist Brazil | Late delivery reviews | Review scores by delivery timing, buyer segments and historical forecasting |
| UCI Online Retail II | Monthly retention | Buyers from the preceding month who returned. The final month is partial. |
| Walmart Forecasting | Store 20 | Store sales and contribution. Holiday comparisons use weekly means. |
| Instacart Market Basket | What goes with Banana? | Highest lift among 40 frequent products with at least 500 shared baskets |
| The Complete Journey | Brand preference | Household concentration by private vs national brand type |

Lab questions use limited keywords. Each source offers sample questions. Click a chart column to inspect its value. Excel and CSV contain the selected study. Print / save PDF uses browser printing. All results are historical and available offline. The service portal uses simulated accounts.

## Validation notes

- Instacart prior baskets supply the pair counts. A product-level probability baseline with 100 pseudo-observations was evaluated on 1,384,617 held-out train lines. Brier score was 0.2196 compared with 0.2404 for a constant global rate. This estimates whether a purchased line is a repeat, not what a specific buyer will buy next.
- Walmart includes 10 holiday and 133 regular weeks. Holiday sales averaged 7.8% higher. This association is descriptive.
- UCI uses identified, positive-price purchases. It skips overlapping dates on the second sheet. Net sales elsewhere retain credits and missing buyer IDs.
- Complete Journey distinguishes a retail discount from a coupon. Changes in basket mix limit causal conclusions. No individual brand names were inferred.

## Optional connections

Run check_integrations.py with the project interpreter to inspect the Power BI files, local Ollama availability, configured SMTP TLS endpoint and Docker engine. It never sends email or publishes code. See docs/OPERATIONS.md for opt-in configuration. The repository workflow includes a disposable Compose smoke test.

A retail analyst can compare five historical datasets independently, investigate delivery issues, save evidence and export reports. Simulated customer accounts support ticket triage and service monitoring.

![Research dashboard](docs/lab.png)

## New in Pro

Start with [the interview case study](docs/CASE.md) and [architecture and operations](docs/OPERATIONS.md). The Research lab uses independent precomputed studies for all five sources. Service portal covers the simulated accounts. Use the account dropdown to review deadlines, reports, dispatch status and corrective actions. Customers see only their own reports and open tickets. The report page retains the latest 40 publications.

The [editable Power BI project](PowerBI/RetailIQ.pbip) includes five report pages and 23 visuals. Open it in Power BI Desktop, refresh and verify totals before presenting.

![Service portal](docs/portal.png)

## Try an investigation

Open Sales analytics and choose Olist Brazil. Set State to ES, Category to bed bath table and Buyer type to First observed order. Apply filters with all dates. Of 183 dated deliveries, 154 were on time. Check the 29 late deliveries before attributing any low ratings to delays. The aggregate data alone cannot establish that relationship. Draft an analyst summary, then use Investigate to log the question. Export a report for review.

## Summary modes

The default uses calculations and recent case events. To use an existing local Ollama model, set $env:RETAILIQ_MODEL to the installed model name in PowerShell before launch. Draft analyst summary sends the selected aggregates to the local service on port 11434. Support → Analyst tools → Draft case handover sends the title, status, assignment and four recent events. Keep confidential information out of the demo. Verify drafts before use. Nothing is sent to customers automatically.

## Power BI and hosting

See [Power BI instructions](PowerBI/README.md) for the included Olist CSV, Power Query and DAX measures.

The Dockerfile is for a private HTTPS deployment. Build from this folder. Set STUDIO_HOST to the exact hostname without scheme, SECRET_KEY to a unique random secret and DEMO_PASSWORD to a separate strong bootstrap secret for first launch. Mount a writable persistent volume at /data owned by the studio container user. Use one replica. Terminate HTTPS at the proxy and preserve the Host header. Remove DEMO_PASSWORD after seeding and assign distinct passwords before granting any access. Run python manage.py monitor separately against the same database for scheduled tasks. Keep the demo private and check dataset redistribution terms before publishing any source archives or images.


Local training application for retail reporting and customer support. The support workspace is synthetic. Retail datasets contains independent historical analyses. The workflow is a simulation independent of NIQ. Email is off by default.

## Upgrade on Windows

From the original RetailIQ directory containing .venv and the Pro, Studio or Historical directory, extract the archive into a new Edge folder. Use the same Python environment as the working Complete site.

```powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\RetailIQ_Edge.zip" -DestinationPath ".\Edge"
.\.venv\Scripts\python.exe .\Edge\start_edge.py
```

The first launch copies the database from Pro (falling back to Studio, Historical or Complete) to Edge/db.sqlite3 using SQLite's backup API, then migrates the copy. This includes password hashes, customers, tickets, snapshots and saved audits. No subsequent synchronisation is performed. Keep the window open. Use http://127.0.0.1:8095/ with your existing analyst password. Stop with Ctrl+C. To restart, repeat only the Python command. The --check-only flag performs the upgrade and checks without starting a server. For a separate existing scale dataset use --scale.

If the password was forgotten, use the following command from the original directory after the first successful upgrade.

```powershell
.\.venv\Scripts\python.exe .\Edge\manage.py changepassword analyst
```

## Historical Sales analytics

Sign in as analyst and select Sales analytics in Historical data. The landing page uses the Olist orders archive. The five independent sources have no shared customer identifier. No raw record download is needed for the interactive dashboard. Choose the source first, then adjust the period and segment filters. Changing an upstream segment resets dependent selections. Use Apply filters before saving. The month, week or hour bounds are inclusive.

- Olist shows payment totals, on-time delivery, review ratings, cancellations and first versus repeat purchases. Payments include freight and all order statuses. Multiple categories remain together and customer identifiers are discarded. Positive review share is not support CSAT.
- Online Retail II covers both worksheets, with 1,067,366 lines after five exclusions. Source overlap has not been deduplicated. Net quantities include credits. Zero-price descriptions are grouped.
- Walmart uses observed store and department weeks, separated by holiday flag. Months with different numbers of weeks may have different totals even if weekly sales are stable.
- The Complete Journey uses the recorded household panel sales value. Brand types are National or Private. There are no inferred company names.
- Instacart shows product counts and reorder rates by hour, department, aisle and the top 500 product names overall. Other product lines are grouped within each aisle. No prices or calendar dates are inferred.

Click a chart point or bar to focus one period. Percentages refer to the filtered total. Quality checks identify items for investigation, not confirmed errors. Use Save audit, Save report or Create case to freeze results in Research records. These records are local and shared among staff users. Reopen recomputes using current data. Downloads on a saved record use stored results. The filtered CSV contains grouped measures. Excel, PDF and PowerPoint are summaries. No external customer receives the files. Use a fictional case subject and avoid entering personal information.

## Simulated account walkthrough

1. In Demo sales, select Orchard and click March. Compare revenue, orders, units and average order value. Switch the chart metric or filter by category, brand and market. Each transaction reference counts as an order. This dataset contains no shopper identities.
2. Quality audit compares sales with the synthetic transaction reference. Use Save audit to retain findings. Rejected imports are tracked separately. Review outliers before publishing. A mismatch with the reference can create a support case when the audit is saved.
3. Open reports takes you to the same customer's snapshots. If all months already match, keep the current version. Manual publishing creates a new version immediately. Use it only after reviewing totals. Download XLSX, PDF, PPTX or CSV. Return with Open quality audit.
4. In Reports, optionally enable daily portal publication and select an IST time. The launcher checks each minute. Once per local day at or after the chosen time, it holds missing, unexpected or changed reference transactions and skips unchanged monthly totals. If held, correct the data and review manually or wait until the next check. There is no backfill for past days. The first successful customer download request per snapshot is recorded from Phase 3 onward. This measures portal access, not confirmed receipt or email delivery.
5. In Support, search by owner or case and filter by urgency. Use Investigating, enter the cause and choose Resolved. A customer can close or reopen a resolved case. The launcher escalates overdue unresolved cases automatically. Refresh to see background changes.
6. Service KPIs compares synthetic historical CSAT, on-time deliveries and SLA compliance against contract targets. Live case counts are separate. Changes tracks requests, decisions and implementation. Activity shows the selected event history.
7. Use Password to change your own account credentials. Use Sign out before switching roles.

## Developer setup

The frontend bundle is included. For a clean local demonstration in a separate empty installation, create a Python 3.12 virtual environment, install requirements.txt, set SECRET_KEY and DEMO_PASSWORD privately, and run python manage.py migrate, python manage.py seed, python manage.py phase1, then python manage.py runserver 127.0.0.1:8095. In a second terminal run python manage.py monitor for scheduled checks. Do not run an additional scheduler when using start_edge.py. To rebuild the UI run npm ci and npm run build. To test run python manage.py test. The local debug server is for private demonstrations only.

## Retail datasets

After analyst login choose Retail datasets. The five included aggregate files work offline. Select a source to see calculated KPIs, time series, top 12 rankings, provenance and a chart CSV. The original support tickets, customer reports and Demo sales remain a simulation. Do not import these archives via Quality audit. There is no shared customer identifier or combined sales total.

### Optional raw archives

Check the source pages and applicable terms first. From the original RetailIQ folder, run this once in another PowerShell window to fetch missing archives. Allow around 420 MiB plus temporary space.

```powershell
.\.venv\Scripts\python.exe .\Edge\manage.py refresh_study --source all --download
```

Raw files stay in Edge/datasets/raw. Existing archives are reused. An identical SHA-256 skips redundant work. For an updated release replace the corresponding archive and run the same command without --download. To process only one, append --source olist or another key below. A source may require login, change its schema or remove the file. If a download fails, obtain the matching ZIP from its source if permitted and save with the indicated name. Failed sources retain their existing charts. Reload the page afterwards. Do not commit raw archives or credentials.

### Credits and scope

- uci.zip • Daqing Chen, Online Retail II, UCI Machine Learning Repository, https://doi.org/10.24432/C5CG6D • Both worksheets aggregated by month and country. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/
- olist.zip • Brazilian E-Commerce Public Dataset by Olist https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce • Orders, customers and reviews aggregated by month, state and service indicators. The Olist-derived summaries are provided under CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/
- walmart.zip • Walmart sales forecasting, training observations only, public copy https://www.kaggle.com/datasets/aslanahmedov/walmart-sales-forecast
- journey.zip • dunnhumby The Complete Journey, transaction_data.csv, public copy https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey
- instacart.zip • The Instacart Online Grocery Shopping Dataset 2017, prior and train orders, public copy https://www.kaggle.com/datasets/yasserh/instacart-online-grocery-basket-analysis-dataset

The last three are third-party copies. Check original provider permissions before redistribution or commercial use. These summaries describe historical samples only. No live merchant feed or official partnership is implied.

## Historical edition features and demo


### Investigate a trend

Choose Demo sales and select Account for your existing synthetic transactions. Choose 36-month scenario for a separate generated series covering five markets and 24 SKUs from January 2024 to December 2026. The scenario is identical for all demo accounts. It is never saved into customer reports. Select Bars and click March 2026 to see a simulated drop. Select the month again to restore all periods.

- Shared From and To months are inclusive and persist in a browser tab. They apply to monthly sales, creation dates in lists, and survey and message dates. The contract, audit, queue counters, notifications, all-period rankings and independent source datasets retain their own scope. All dates clears the period.
- Growth uses the calendar month immediately before the focus month and the same month a year earlier. Without a positive baseline the dashboard displays No baseline. The last visible month is highlighted by default.
- Shares use the filtered total. They are not estimates of external market share. The doughnut groups small categories into Other. Only products with observed activity appear in rankings.
- Monthly outliers compare against the previous three to six observed months. A deviation over 35 percent prompts a review. Daily Quality audit uses a separate method.
- Export filtered CSV saves monthly totals grouped by market, category, brand and SKU. Reports still publishes the full account snapshot.

### Handle a customer query

1. In Customer profile, save a fictional contact, market, channel, named manager and delivery requirements. The original contract dates, schedule and service targets come from the demo. Add a joint business plan milestone with an owner and deadline and update the completion percentage.
2. In Support, create a case or use an existing one. Expand Analyst tools to classify, route and record the root cause, corrective action and prevention. Add private notes there. Assignment is a workflow record, not a message to a real team.
3. Click Investigating. Use the public reply box for a customer-safe explanation, then click Resolved. Customer users can see the assigned owner, case events and resolution. They cannot access analyst notes, investigation fields, profiles or knowledge articles.
4. Use a private browser window for the customer account orchard. If needed, set its password locally after the first upgrade using the command below. Do not share passwords in chat. Under Support, rate a resolved or closed case once. A 4 or 5 counts as satisfied. A reopened case retains its original rating.
5. Open Customer profile as analyst to see the CSAT calculation. It uses submitted live surveys in the selected period. With no responses, it shows No ratings. Service KPIs still uses historical demo feedback.
6. In Knowledge & SOPs, review procedures and add customer-specific solution guides. Notifications includes cross-module search within the selected customer. It updates each minute while visible. Open any case result to view it regardless of the shared date filter.

```powershell
.\.venv\Scripts\python.exe .\Edge\manage.py changepassword orchard
```

For local training only. SMTP is opt-in. External ticketing and live NIQ feeds are outside this demonstration. The five historical dataset summaries remain independent from synthetic account analytics.