# RetailIQ Local

This self-contained application uses the working Python environment and a copy of your existing database. No new package install is required for the dashboard. Extract outside OneDrive to keep output files off synced folders.

## First launch in Windows PowerShell

```powershell
$root = "C:\Users\prath\OneDrive\Desktop\RetailIQ"
$app = "$env:LOCALAPPDATA\RetailIQ_Local"
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\RetailIQ_Local.zip" -DestinationPath $app -ErrorAction Stop
& "$root\.venv\Scripts\python.exe" "$app\start_local.py" --original $root
```

On later launches skip Expand-Archive. Keep PowerShell open. Stop with Ctrl+C. The browser opens http://127.0.0.1:8097/ using your existing analyst credentials. If no browser opens, use that URL manually. Click Offline setup to review results. On first use the launcher copies Edge, Pro, Studio, Historical or Complete in that order. Your existing Windows environment must already contain the parent .env, db.sqlite3 and .venv. No ongoing synchronization occurs. Do not start two copies at once.

## What completes locally

- Local hosting binds to loopback. A local Git repository is initialized in this new folder if Git is available. The first snapshot contains only release files. There is no GitHub remote, push or cloud deployment.
- The default email mode never connects to Gmail. A loopback SMTP smoke test checks a generated PDF attachment. Scheduled alerts and publication emails are stored directly as .eml files in LocalInbox. The Gmail example is only a profile for later use. Do not put credentials in project files.
- The launcher checks a running Ollama instance at 127.0.0.1 port 11434. It tries a locally installed completion model with a short prompt. No download is attempted. If the model is absent or slow, calculated summaries remain available.
- Docker checks only the local engine, Compose and an already cached RetailIQ image if available. It never pulls a new image. Docker is optional for this launcher.
- The Power BI project has 5 pages and 23 visuals. In Power BI Desktop open PowerBI/RetailIQ.pbip, refresh the embedded data and confirm the unfiltered Olist total of 99,441 orders. Use File → Save As and select Power BI file (.pbix) in the same folder. The next launch checks for a readable PBIX container with a model. This is separate from Desktop validation.

Stored reports, database and inbox may contain private business details. Keep them local. Offline mode covers the launcher and its child processes. Optional external source links, online tools and developer workflows are outside the offline setup. The original Edge notes and data credits are in docs/EDGE_REFERENCE.md. Use the launch instructions here instead of earlier version commands.
