# RetailIQ Edge architecture

```mermaid
flowchart TB
    B[Analyst browser] --> A[Django and React]
    U[Customer portal] --> A
    A --> D[(SQLite or PostgreSQL)]
    A --> H[Historical aggregates]
    A -->|Optional drafts| L[Local Ollama]
    Z[Local ZIP files] --> W[Hourly source watcher]
    W --> H
    W --> P[Olist CSV and Power BI project]
    M[Minute monitor] --> Q[Quality checks]
    Q --> D
    M --> S[SLA and report dispatch]
    S --> D
    S --> F[Dispatch deduplication]
    F --> I[Offline inbox]
    F -->|Live mode| G[Email control]
    A --> C[Staff preview and confirmation]
    C --> G
    C --> R[Email records and audit]
    G -->|Enabled| E[Gmail SMTP with STARTTLS]
```

## Start on Windows

Keep the original parent directory with .env, db.sqlite3 and .venv intact. Run start_edge.py in a fresh Pro directory. The first launch selects Pro, then Studio, then Historical, then Complete and makes an independent SQLite backup. The previous locations remain unchanged. Use the existing analyst password. Only one monitor should run per database.

## Delivery and support

In Reports, enable scheduled publication at an IST time. The monitor checks every minute while running. It records one decision per local day. If reference checks fail it holds publication. If the report is current no new report is sent. Each newly scheduled publication creates one PDF email preview. Manual reports remain portal-only. Only simulated account data enters these reports.

Open Service portal to view alerts within two hours of a resolution deadline and once overdue. A resolved case is excluded. The first successful authenticated customer download is recorded. It does not prove the customer read the file. The preview EML uses a dummy address. The deadline monitor can miss the warning window while stopped.

By default no email leaves the application. In an authorized environment set SMTP_HOST, SMTP_PORT (default 587 with STARTTLS), SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SLA_TO and REPORT_TO_1 for client ID 1, or the matching numeric suffix for other clients. Set RETAILIQ_SEND=YES only for approved recipients. Set environment variables on the monitor process before startup. No credentials are bundled. Check recipients independently. Existing previews are never resent automatically. If SMTP submission fails or is interrupted, inspect the dispatch log and mail provider before any manual retry. SMTP acceptance is not inbox delivery.

The support assistant retrieves matching account guides using title and event keywords. It proposes checks and a response for human review. Optional local AI drafts use an existing installed Ollama model via RETAILIQ_MODEL. No action or external reply is automatic.

## Rebuilding the historical study

Precomputed results work without scikit-learn installed. To retrain, install requirements.txt in a separate development environment. From Edge run the commands below with the appropriate Python interpreter.

```sh
python manage.py refresh_study --source all --download
python manage.py watch_sources
```

The first command fetches missing archives and rebuilds all five studies. Use --source with one of olist, uci, instacart, walmart or journey for an individual archive. If unavailable, obtain the original archive from the listed source and save it as datasets/raw/olist.zip. The second command checks locally supplied archives hourly and processes changed file hashes. Run only one watcher. Use --once for a single check. Place completed ZIP files atomically. The watcher does not poll external websites. Back up edited BI visuals before rebuilding because the report generator overwrites its managed files.

## Deployment and CI

The private deployment template expects Docker Compose, an HTTPS reverse proxy preserving Host, and persistent PostgreSQL storage. Use project-specific environment variables PGPASSWORD, RETAILIQ_SECRET, STUDIO_HOST (hostname only), and RETAILIQ_BOOTSTRAP (first launch). Run docker compose up --build -d from Pro and proxy HTTPS to 127.0.0.1 port 8090. Remove the bootstrap variable after seeding. Set different passwords for all seeded accounts before granting any access. The monitor runs separately. No external email variables are mapped by default. Check docker compose logs and back up PostgreSQL before upgrades. Cloud hosting, DNS and TLS certificates are not included.

Use a private repository for development. Keep .env, raw archives, databases, passwords and model caches excluded. Review dataset terms before sharing. The bundled workflow installs dependencies, rebuilds the frontend, runs Django tests, checks migrations and builds the container. A local test pass does not verify an external CI runner or a hosted deployment.
