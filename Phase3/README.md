# RetailIQ • Phase 3

Local training application for retail reporting and customer support. Data is synthetic. This project does not connect to NIQ, CSO, MSD or an email service.

## Upgrade on Windows

From the original RetailIQ directory containing .venv and the Phase2 directory, extract the archive into a new Phase3 folder. Use the same Python environment as the working Phase 2 site.

```powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\RetailIQ_Phase3.zip" -DestinationPath ".\Phase3"
.\.venv\Scripts\python.exe .\Phase3\phase3_start.py
```

The first launch backs up Phase2/db.sqlite3 to Phase3/db.sqlite3 using SQLite's backup API, then migrates the copy. This includes password hashes, customers, tickets, snapshots and saved audits. No subsequent synchronisation is performed. Keep the window open. Use http://127.0.0.1:8030/ with your Phase 2 analyst password. Stop with Ctrl+C. To restart, repeat only the Python command. The --check-only flag performs the upgrade and checks without starting a server. For a separate existing Phase 2 scale dataset use --scale.

If the password was forgotten, use the following command from the original directory after the first successful upgrade.

```powershell
.\.venv\Scripts\python.exe .\Phase3\manage.py changepassword analyst
```

## Walkthrough

1. In Sales analytics, select Orchard and click March. Compare revenue, orders, units and average order value. Switch the chart metric or filter by category, brand and market. Each transaction reference counts as an order. This dataset contains no shopper identities.
2. Quality audit compares sales with the synthetic transaction reference. Use Save audit to retain findings. Rejected imports are tracked separately. Review outliers before publishing. A mismatch with the reference can create a support case when the audit is saved.
3. Open reports takes you to the same customer's snapshots. If all months already match, keep the current version. Manual publishing creates a new version immediately. Use it only after reviewing totals. Download XLSX, PDF, PPTX or CSV. Return with Open quality audit.
4. In Reports, optionally enable daily portal publication and select an IST time. The launcher checks each minute. Once per local day at or after the chosen time, it holds missing, unexpected or changed reference transactions and skips unchanged monthly totals. If held, correct the data and review manually or wait until the next check. There is no backfill for past days. The first successful customer download request per snapshot is recorded from Phase 3 onward. This measures portal access, not confirmed receipt or email delivery.
5. In Support, search by owner or case and filter by urgency. Use Investigating, enter the cause and choose Resolved. A customer can close or reopen a resolved case. The launcher escalates overdue unresolved cases automatically. Refresh to see background changes.
6. Service KPIs compares synthetic historical CSAT, on-time deliveries and SLA compliance against contract targets. Live case counts are separate. Changes tracks requests, decisions and implementation. Activity shows the latest 100 events.
7. Use Password to change your own account credentials. Use Sign out before switching roles.

## Developer setup

The frontend bundle is included. For a clean local demonstration in a separate empty installation, create a Python 3.12 virtual environment, install requirements.txt, set SECRET_KEY and DEMO_PASSWORD privately, and run python manage.py migrate, python manage.py seed, python manage.py phase1, then python manage.py runserver 127.0.0.1:8030. In a second terminal run python manage.py monitor for scheduled checks. Do not run an additional scheduler when using phase3_start.py. To rebuild the UI run npm ci and npm run build. To test run python manage.py test. The local debug server is for private demonstrations only.
