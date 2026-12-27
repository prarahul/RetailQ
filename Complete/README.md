# RetailIQ • Complete

Local training application for retail reporting and customer support. The support workspace is synthetic. Retail datasets contains independent historical analyses. This project does not connect to NIQ, CSO, MSD or an email service.

## Upgrade on Windows

From the original RetailIQ directory containing .venv and the Phase4 directory, extract the archive into a new Complete folder. Use the same Python environment as the working Phase 4 site.

```powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\RetailIQ_Complete.zip" -DestinationPath ".\Complete"
.\.venv\Scripts\python.exe .\Complete\start_complete.py
```

The first launch backs up Phase4/db.sqlite3 to Complete/db.sqlite3 using SQLite's backup API, then migrates the copy. This includes password hashes, customers, tickets, snapshots and saved audits. No subsequent synchronisation is performed. Keep the window open. Use http://127.0.0.1:8050/ with your Phase 4 analyst password. Stop with Ctrl+C. To restart, repeat only the Python command. The --check-only flag performs the upgrade and checks without starting a server. For a separate existing Phase 4 scale dataset use --scale.

If the password was forgotten, use the following command from the original directory after the first successful upgrade.

```powershell
.\.venv\Scripts\python.exe .\Complete\manage.py changepassword analyst
```

## Walkthrough

1. In Sales analytics, select Orchard and click March. Compare revenue, orders, units and average order value. Switch the chart metric or filter by category, brand and market. Each transaction reference counts as an order. This dataset contains no shopper identities.
2. Quality audit compares sales with the synthetic transaction reference. Use Save audit to retain findings. Rejected imports are tracked separately. Review outliers before publishing. A mismatch with the reference can create a support case when the audit is saved.
3. Open reports takes you to the same customer's snapshots. If all months already match, keep the current version. Manual publishing creates a new version immediately. Use it only after reviewing totals. Download XLSX, PDF, PPTX or CSV. Return with Open quality audit.
4. In Reports, optionally enable daily portal publication and select an IST time. The launcher checks each minute. Once per local day at or after the chosen time, it holds missing, unexpected or changed reference transactions and skips unchanged monthly totals. If held, correct the data and review manually or wait until the next check. There is no backfill for past days. The first successful customer download request per snapshot is recorded from Phase 3 onward. This measures portal access, not confirmed receipt or email delivery.
5. In Support, search by owner or case and filter by urgency. Use Investigating, enter the cause and choose Resolved. A customer can close or reopen a resolved case. The launcher escalates overdue unresolved cases automatically. Refresh to see background changes.
6. Service KPIs compares synthetic historical CSAT, on-time deliveries and SLA compliance against contract targets. Live case counts are separate. Changes tracks requests, decisions and implementation. Activity shows the selected event history.
7. Use Password to change your own account credentials. Use Sign out before switching roles.

## Developer setup

The frontend bundle is included. For a clean local demonstration in a separate empty installation, create a Python 3.12 virtual environment, install requirements.txt, set SECRET_KEY and DEMO_PASSWORD privately, and run python manage.py migrate, python manage.py seed, python manage.py phase1, then python manage.py runserver 127.0.0.1:8050. In a second terminal run python manage.py monitor for scheduled checks. Do not run an additional scheduler when using start_complete.py. To rebuild the UI run npm ci and npm run build. To test run python manage.py test. The local debug server is for private demonstrations only.

## Retail datasets

After analyst login choose Retail datasets. The five included aggregate files work offline. Select a source to see calculated KPIs, time series, top 12 rankings, provenance and a chart CSV. The original support tickets, customer reports and Sales analytics remain a simulation. Do not import these archives via Quality audit. There is no shared customer identifier or combined sales total.

### Optional raw archives

Check the source pages and applicable terms first. From the original RetailIQ folder, run this once in another PowerShell window to fetch missing archives. Allow around 420 MiB plus temporary space.

```powershell
.\.venv\Scripts\python.exe .\Complete\manage.py retail_data --download
```

Raw files stay in Complete/datasets/raw. Existing archives are reused. An identical SHA-256 skips redundant work. For an updated release replace the corresponding archive and run the same command without --download. To process only one, append --source olist or another key below. A source may require login, change its schema or remove the file. If a download fails, obtain the matching ZIP from its source if permitted and save with the indicated name. Failed sources retain their existing charts. Reload the page afterwards. Do not commit raw archives or credentials.

### Credits and scope

- uci.zip • Daqing Chen, Online Retail II, UCI Machine Learning Repository, https://doi.org/10.24432/C5CG6D • Both worksheets aggregated by month and country. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/
- olist.zip • Brazilian E-Commerce Public Dataset by Olist https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce • Orders, customers and reviews aggregated by month, state and service indicators. The Olist-derived summaries are provided under CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/
- walmart.zip • Walmart sales forecasting, training observations only, public copy https://www.kaggle.com/datasets/aslanahmedov/walmart-sales-forecast
- journey.zip • dunnhumby The Complete Journey, transaction_data.csv, public copy https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey
- instacart.zip • The Instacart Online Grocery Shopping Dataset 2017, prior and train orders, public copy https://www.kaggle.com/datasets/yasserh/instacart-online-grocery-basket-analysis-dataset

The last three are third-party copies. Check original provider permissions before redistribution or commercial use. These summaries describe historical samples only. No live merchant feed or official partnership is implied.

## Complete edition features and demo

Start in the original RetailIQ folder. This edition imports the Phase4 database once, falling back to Phase3 if Phase4 is absent or empty. Changes after the copy stay separate. Use only one active launcher for scheduled tasks. You can reuse Phase4 raw files without copying them using the retail_data command with --folder .\Phase4\datasets\raw. Do not put raw archives, passwords or customer records in version control.

### Investigate a trend

Choose Sales analytics and select Account for your existing synthetic transactions. Choose 36-month scenario for a separate generated series covering five markets and 24 SKUs from January 2024 to December 2026. The scenario is identical for all demo accounts. It is never saved into customer reports. Select Bars and click March 2026 to see a simulated drop. Select the month again to restore all periods.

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
.\.venv\Scripts\python.exe .\Complete\manage.py changepassword orchard
```

For local training only. The application does not send emails, connect to external ticketing platforms or ingest live NIQ data. The five historical dataset summaries remain independent from synthetic account analytics.
