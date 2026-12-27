# RetailIQ
A local retail analytics and customer support demo for a missing sales feed. Built with Django REST Framework, React and SQL. Synthetic records only.

![Orchard dashboard](docs/overview.png)

## Run on Windows
Extract the full ZIP to a writable folder. Install Python 3.12 with the Python launcher. Double-click **start.cmd**. Internet access is needed on first launch to install Python dependencies. The prebuilt React bundle is included. Keep the terminal open. If the browser opens early, refresh http://127.0.0.1:8000 once the server starts.

Sign in as **analyst**. The console prints the generated local demo password, also stored as DEMO_PASSWORD in .env. The demo accounts orchard and harbour share that password. Do not expose this installation to a network. Stop with Ctrl+C. Reopening preserves the local database.

For macOS/Linux or manual setup, use Python 3.12 in a virtual environment and run:

```sh
python -m pip install -r requirements.txt
python launch.py
```

## Five-minute walkthrough

1. Choose Orchard. February has 2,000 transactions worth ₹300,000. March has 1,500 worth ₹225,000. The customer sees a 25% drop. Download the initial report under Reports.
2. Open Support and click Investigating. The 500 missing transaction IDs are T4500 through T4999. The simulated late feed is samples/march.csv.
3. Under Quality import march.csv for Orchard once. Confirm 500 accepted and zero rejected. Overview should now show 2,000 transactions, ₹300,000 and 0.0% change for March. The previous publication remains unchanged.
4. Under Reports click Publish snapshot. Download both versions. The sample folder contains equivalent before and after files numbered 1 and 3. Snapshot 2 belongs to Harbour.
5. Under Support enter “A late feed omitted 500 March transactions. Imported the missing records and reconciled ₹75,000. Check transaction counts before release.” Click Resolved.
6. Sign out, sign in as orchard and verify the new report. Click Closed or Reopened in Support. Check Activity.
7. Optional: as analyst import samples/errors.csv for Orchard. A duplicate, invalid amount and unknown SKU should create three rejections and one case. Under Changes try requesting a report reissue, approving it with an impact note and recording implementation.

## Validation and development
Run python manage.py test. Rebuild the UI after editing app.jsx with npm ci and npm run build on Node 22. The project includes a GitHub Actions test/build workflow. For a clean repeat of the demo extract a separate copy. Every seed command leaves existing clients intact.

CSV input must be UTF-8, under 8 MB, max 50,000 data rows. Header must match samples/march.csv. Use ISO dates. Store IDs run from 1 to 1000, SKUs 1 to 500, quantities 1 to 10000. SKU prices in INR repeat every ten IDs starting at 45, 60, 90, 100, 120, 150, 180, 200, 240, 315. Amount equals units × price. This is append-only ingestion. Correct rejected IDs before resubmitting.

## Optional scale run
Use a fresh folder with a new database. In PowerShell after installing requirements, run these commands BEFORE launch.py.

```powershell
$env:DEMO_PASSWORD = [guid]::NewGuid().ToString()
$env:SECRET_KEY = [guid]::NewGuid().ToString()
python manage.py migrate
python manage.py seed --scale
$env:DEMO_PASSWORD
python manage.py runserver --noreload
```

Keep those two values for subsequent runs. This separate mode loads five clients, 36 months and 1,000,000 synthetic sales in 25,000-row batches. It does not include the missing-feed scenario. It can take several minutes. Scale mode tests data volume only.

## Optional Docker Compose
After the first local launch creates .env, stop the local server. Run docker compose up --build. This uses a separate PostgreSQL volume, Redis and a Celery worker with one embedded scheduler. It publishes daily at 09:00 IST and checks overdue cases every five minutes. Stop with docker compose down. Keep .env private. Do not use scheduled publication for real customer work.

See docs/requirements.md for the data model, API, KPI definitions and limitations. docs/PowerBI.md and docs/analytics.sql provide a Power BI starting point. No external logins, cloud deployment or live NIQ data are needed.

Import docs/RetailIQ.postman_collection.json into Postman. Set the password variable locally and run Start session and Sign in first with cookies enabled. Open case and Publish write demo records.
