# RetailIQ | Retail analytics and customer support

RetailIQ connects a retail investigation to the work of a customer support analyst. Explore historical orders, compare service outcomes and document a finding. In a separate simulated customer account, investigate an exception, publish a corrected report and track its delivery.

![Olist research dashboard](docs/view1.png)

## A three-minute demonstration

1. Select Olist Brazil in Research lab. Compare the 99,441 recorded orders with the 96,470 that have dates for evaluating delivery.
2. Filter to ES, bed bath table and first observed orders. Of 183 comparable deliveries, 29 arrived late. Explain why the other two orders cannot be scored.
3. In the simulated account, compare the current source with the latest published snapshot. Review rejected rows and investigate the discrepancy before republishing. Verify the new report against the audit.
4. Preview a customer update and confirm the attachment belongs to the correct account. In local mode, inspect the local inbox. Keep customer-facing responses separate from internal notes.

## Project guide

- [Case study and résumé](docs/CASE.md) · [Interview and release checklist](docs/HANDOFF.md)
- [System architecture](docs/OPERATIONS.md) · [Power BI Desktop](PowerBI/README.md)
- [Data sources and methods](docs/EDGE_REFERENCE.md)

The historical sources and simulated clients are separate. This portfolio application does not connect to NIQ systems. Its reports and support workflows demonstrate comparable analyst tasks.

## Local diagnostics

Run `python verify_local.py` using the Python environment with the project dependencies. This checks the BI assets, loopback email with a PDF, Docker context and optional local AI. It makes no model downloads. Set `RETAILIQ_PREFERRED_MODEL` to prefer an installed model. The default is llama3:8b. A cold model can take up to 180 seconds per generation. The normal launcher retains calculated summaries if AI is unavailable.

For an existing installation, start the application as below. For a fresh checkout see [the setup checklist](docs/HANDOFF.md).


```powershell
$root = "C:\Users\prath\OneDrive\Desktop\RetailIQ"
$app = "$env:LOCALAPPDATA\RetailIQ_Local"
& "$root\.venv\Scripts\python.exe" "$app\start_local.py" --original $root
```

Keep PowerShell open. Stop with Ctrl+C. The browser opens http://127.0.0.1:8097/ using your existing analyst credentials. If no browser opens, use that URL manually. Click Offline setup to review results. On first use the launcher copies Edge, Pro, Studio, Historical or Complete in that order. Your existing Windows environment must already contain the parent .env, db.sqlite3 and .venv. No ongoing synchronization occurs. Do not start two copies at once.

## What completes locally

- Local hosting binds to loopback. A local Git repository is initialized in this new folder if Git is available. The first snapshot contains only release files. The launcher does not push or deploy.
- The default email mode never connects to Gmail. A loopback SMTP smoke test checks a generated PDF attachment. Scheduled alerts and publication emails are stored directly as .eml files in LocalInbox. The Gmail example is only a profile for later use. Do not put credentials in project files.
- The launcher checks a running Ollama instance at 127.0.0.1 port 11434. It tries a locally installed completion model with a short prompt. No download is attempted. If the model is absent or slow, calculated summaries remain available.
- Docker checks only the local engine, Compose and an already cached RetailIQ image if available. It never pulls a new image. Docker is optional for this launcher.
- The Power BI project has 5 pages and 23 visuals. In Power BI Desktop open PowerBI/RetailIQ.pbip, refresh the embedded data and confirm the unfiltered Olist total of 99,441 orders. Use File → Save As and select Power BI file (.pbix) in the same folder. The next launch checks for a readable PBIX container with a model. This is separate from Desktop validation.

Stored reports, database and inbox may contain private business details. Keep them local. Offline mode covers the launcher and its child processes. Optional external source links, online tools and developer workflows are outside the offline setup. The original Edge notes and data credits are in docs/EDGE_REFERENCE.md. Use the launch instructions here instead of earlier version commands.

## Connected Gmail and public portfolio

For the local connected launcher, use `python start_connected.py` with the environment that contains the project dependencies. It prompts for a Gmail App Password without echoing it, checks authentication and leaves sending disabled until staff explicitly enable it.

For the public portfolio, use the free Render Docker blueprint and a separate Neon PostgreSQL project. The public build locks external email and leaves the local database private. The complete instructions and deployment checks are in [Connected and public deployment](docs/PUBLIC_DEPLOYMENT.md).
