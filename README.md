# RetailIQ

**Retail analytics, data quality and customer support in one analyst workspace**

[Open the hosted demo](https://retailiq-demo-1gr1.onrender.com/) · [Run it locally](#start) · [Follow a case](#orchard) · [Explore the code](#architecture) · [Troubleshooting](#help)

> **A customer asks why March revenue fell by 25%.** Before explaining a change in demand, can you prove the sales feed was complete? In the Orchard exercise, 500 missing transactions explain the entire ₹75,000 gap. This guide takes you from the original ticket to a corrected customer report.

![RetailIQ Sales analytics showing Olist Brazil filters, order totals and the comparison by buyer segment](docs/view1.png)

**Two workspaces, two kinds of evidence.** Historical data lets you investigate real retail questions using five independent studies. Simulated accounts let you practise ticket handling, data correction, reporting and customer communication without touching real customer records. Switching a historical dataset never changes the customer attached to a support case.

The hosted demo requires an account. For a hands-on walkthrough with your own credentials and fresh sample data, use the [local setup](#start). Screenshots show example sessions. Filters, account state and report numbers can differ.

## Reader’s guide

| If you are… | Start here | What you can check |
|---|---|---|
| Reviewing the project | [1. Three-minute tour](#tour) | A finding, its evidence and a customer outcome |
| Running it for the first time | [2. Quick start](#start) | A working local account and sample files |
| Exploring historical data | [3. Research lab](#research) · [4. Olist case](#olist) | Five studies, screenshots and a reproducible calculation |
| Practising customer support | [5. Orchard case](#orchard) · [6. Service desk](#service) | Reconciliation, triage, escalation and closure |
| Preparing a delivery | [7. Reports and email](#delivery) · [8. Power BI](#bi) | Publishing, attachment selection and cross-checks |
| Maintaining the application | [9. Architecture](#architecture) · [10. Deployment](#deploy) | Code map, data boundaries and runtime settings |
| Checking a release | [11. Verification](#verify) · [12. Troubleshooting](#help) | Expected results and recovery steps |
| Reusing the research | [13. Sources and scope](#sources) | Provenance, interpretation and licensing |

<a id="tour"></a>
## 1. Three-minute tour

1. **Find a pattern.** In **Research lab**, choose **Olist Brazil** and ask about late delivery reviews. Compare the share of four- and five-star reviews in the two delivery groups.
2. **Test the finding.** In **Sales analytics**, narrow the selection to ES, bed bath table and first observed orders. There are 185 orders, but only 183 can be scored for delivery timing. Explain why that changes the calculation.
3. **Resolve a separate customer problem.** In **Simulated accounts**, choose **Orchard**. Compare March in **Quality audit** with the published report. If someone already corrected this account, review the latest matching report or use a fresh local demo.
4. **Show the handover.** Open **Reports**, identify the correct version and preview an update in **Email Centre**. The hosted version does not send external mail.

```mermaid
flowchart LR
    subgraph H["Historical data"]
      A["Choose a study"] --> B["Filter and compare"] --> C["Save research evidence"]
    end
    subgraph S["Simulated accounts"]
      D["Open a ticket"] --> E["Check the feed"] --> F["Publish a report"] --> G["Update the customer"]
    end
```

<a id="start"></a>
## 2. Quick start

### Pick the right edition

| Edition | Data | Email | Entry point |
|---|---|---|---|
| Hosted portfolio | Separate Neon PostgreSQL demo | Preview only | [Sign in](https://retailiq-demo-1gr1.onrender.com/) |
| Fresh local demo | New SQLite database | Locked in the example below | Django development server |
| Existing offline installation | Independent copy of a previous local database | Local previews and inbox | `start_local.py` |
| Connected laptop | Existing local SQLite database | Staff-confirmed Gmail after setup | `start_connected.py` |

### Fresh checkout on Windows

Use Python 3.12, Git and a new PowerShell window. Run commands from the **repository root** containing `manage.py`. The frontend bundle is included. You can run the demo without Node, Docker, Power BI, Ollama or a Gmail account.

```powershell
git clone https://github.com/prarahul/RetailQ.git
Set-Location RetailQ
py -3.12 -m venv .venv
$py = (Resolve-Path ".\.venv\Scripts\python.exe").Path
& $py -m pip install -r requirements.txt
& $py manage.py check
```

For a **new local database only**, use a clean shell without production database variables. The following session generates a temporary signing key and prompts privately for a new demo password. Use a unique password. Local seed accounts share it initially.

```powershell
if ($env:PGHOST -or $env:DATABASE_URL -or $env:RETAILIQ_PUBLIC -or $env:STUDIO_HOST -or $env:RETAILIQ_SCALE -or (Test-Path .\db.sqlite3)) {
    throw "Use a fresh local checkout and a shell without database overrides."
}
$env:SECRET_KEY = & $py -c "import secrets; print(secrets.token_urlsafe(48))"
$env:RETAILIQ_EMAIL_LOCK = "1"
$env:RETAILIQ_DISPATCH_MODE = "preview"
& $py manage.py migrate
if ($LASTEXITCODE) { throw "Migration failed" }
$pw = Read-Host "Choose a local demo password" -AsSecureString
try {
    $env:DEMO_PASSWORD = [System.Net.NetworkCredential]::new("", $pw).Password
    & $py manage.py seed
    if ($LASTEXITCODE) { throw "Seed failed" }
} finally {
    Remove-Item Env:DEMO_PASSWORD -ErrorAction SilentlyContinue
    $pw.Dispose()
}
& $py manage.py phase1
if ($LASTEXITCODE) { throw "Fixture validation failed" }
& $py manage.py runserver 127.0.0.1:8097 --noreload
```

Open **[localhost on port 8097](http://127.0.0.1:8097/)**. Sign in as `analyst` with the password you chose. The standard seed creates Orchard and Harbour, 9,500 loaded sales, an initial report for each account and two practice CSVs. The local customer usernames are `orchard` and `harbour`. Hosted customer logins start disabled.

**Restart later** from the same folder. Keep the same private signing key across restarts if you need sessions to survive. A new temporary key can require a new sign-in.

```powershell
$env:RETAILIQ_EMAIL_LOCK = "1"
$env:RETAILIQ_DISPATCH_MODE = "preview"
& .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8097 --noreload
```

For scheduled checks, run `manage.py monitor` with the same interpreter, database and email restrictions in a second terminal. Stop each process with **Ctrl+C**. Run only one monitor per database.

<details>
<summary><strong>Already have an older RetailIQ installation?</strong></summary>

Use a separate application folder and a previous installation containing both `.env` and `db.sqlite3`. The source must meet the launcher's migration requirements. Back it up first.

```powershell
$original = Read-Host "Full path to the previous installation"
& .\.venv\Scripts\python.exe start_local.py --original $original
```

On first use the launcher looks for prior editions such as Edge, Pro, Studio, Historical and Complete. It copies eligible data, checks integrity, applies migrations and starts the server and monitor. Later edits are independent. Use your existing credentials. Do not run this alongside another server on port 8097.

</details>

<a id="research"></a>
## 3. Research lab

Choose **Research lab → Dataset** in the top bar. The selection follows you into **Retail datasets**, **Sales analytics** and **Research records** for that session. Switching studies clears incompatible filters. A source-specific link can change the selection again.

**Research lab** describes the full study. **Sales analytics** applies your filters to the figures and exports. When two numbers disagree, check the source, period, unit and filters before treating either as wrong.

| Dataset | Try this question | What to look for |
|---|---|---|
| Olist Brazil | Late delivery reviews | Delivery dates, review scores and buyer segments |
| UCI Online Retail II | Monthly retention | Customers who purchased in the preceding month and returned |
| Walmart Forecasting | Store 20 | Weekly store sales and holiday comparisons |
| Instacart Market Basket | What goes with Banana? | Products that occur together more often than expected |
| The Complete Journey | Brand preference | Household purchases by national or private brand type |

The question box recognises supported keywords. Start with the examples. Click a chart column to inspect a value. Save the question, filters, evidence and next check with the investigation.

### Screenshot gallery

| Olist Brazil · delivered order payments | UCI Online Retail II · identified purchases |
|---|---|
| [![Olist monthly payments in Brazilian reais](docs/olist.png)](docs/olist.png) | [![UCI gross identified purchases in pounds](docs/uci.png)](docs/uci.png) |
| **Walmart · weekly sales** | **Instacart · product frequency** |
| [![Walmart sales by calendar month](docs/walmart.png)](docs/walmart.png) | [![Instacart product frequencies in prior baskets](docs/instacart.png)](docs/instacart.png) |
| **The Complete Journey · weekly sales** | **Research records · saved evidence** |
| [![Weekly sales for The Complete Journey](docs/journey.png)](docs/journey.png) | [![Research records with the saved question and findings](docs/view6.png)](docs/view6.png) |

<details>
<summary><strong>How to interpret retention, basket lift and brand share</strong></summary>

- **Retention** divides the number of returning buyers by the number of eligible buyers in the preceding month. UCI's final month is incomplete. Compare equal periods.
- **Basket lift** compares the observed frequency of a pair with what independent purchasing would predict. A lift above 1 indicates a positive association. The Instacart study limits candidates to 40 frequent products and requires at least 500 shared baskets.
- **Brand share** divides a brand's selected metric by that metric across the current selection. If you filter to Label 6 only, its share is 100% by construction. Clear the brand filter to compare brands in the same market and category. Label 6 is a simulated label. These shares cannot establish market-wide share.
- **Holiday sales** use weekly means. The Walmart sample contains 10 holiday and 133 regular weeks. Higher sales in holiday weeks alone do not establish a holiday effect.

</details>

<a id="olist"></a>
## 4. Worked case · Are late deliveries associated with lower ratings?

### Establish the baseline

| Measure | Count | Interpretation |
|---|---:|---|
| Recorded orders | 99,441 | All Olist orders in the study |
| Orders with comparable dates | 96,470 | Eligible for the delivery-rate calculation |
| On time | 89,936 | Delivered by the promised date |
| Late | 6,534 | Comparable orders minus on-time orders |
| Unscored | 2,971 | Missing a usable comparison |

**On-time rate = 89,936 ÷ 96,470 = 93.23%.** Counting all unscored orders as late would understate performance.

### Narrow the question

In **Sales analytics**, choose **Olist Brazil**, clear the previous filters and select **ES → bed bath table → first observed**. Leave the date range unrestricted.

![Olist filtered to the ES first-observed buyer segment with the selected category](docs/view3.png)

Of **185 orders**, 183 have comparable dates. Of those, 29 were late and 154 were on time. That gives **84.15% on time**, about **9.07 percentage points below** the overall result. The two unscored orders stay outside both outcomes. “First observed” refers to this data window.

### Check the reviews separately

Return to the full Olist study before comparing review groups. A single order can have multiple reviews.

| Delivery group | Reviews | Four or five stars | Positive share |
|---|---:|---:|---:|
| On time | 89,944 | 74,334 | 82.64% |
| Late | 6,409 | 1,712 | 26.71% |

**Analyst conclusion.** The positive-review share was 55.93 percentage points lower for late deliveries. Check whether delays cluster by month, region or category before recommending an operational change. The figures show an association. They cannot establish why a customer left a low rating.

[Read the case notes](docs/CASE.md) · [Check the source methodology](docs/EDGE_REFERENCE.md)

<a id="orchard"></a>
## 5. Worked case · The missing ₹75,000

**Customer message** “March revenue fell 25%. Can you verify the store feed?”

Use a fresh **local Orchard** account for this exercise. It changes the selected demo database. On a shared deployment, review existing evidence before importing or publishing anything.

```mermaid
flowchart TD
    A["Open Orchard P2 ticket"] --> B["Compare March feed with reference"]
    B --> C{"Missing or changed rows?"}
    C -->|Yes| D["Investigate source and import correction"]
    D --> E["Review accepted and rejected rows"]
    E --> B
    C -->|No| F{"Latest report matches?"}
    F -->|No| G["Publish reviewed snapshot"]
    G --> H["Recheck revenue, orders and units"]
    H --> F
    F -->|Yes| I["Record evidence and update customer"]
```

### Run the exercise

1. **Triage.** Select **Orchard → Support**. Find the March ticket and mark it **Investigating**. Record the affected month, report and customer impact.
2. **Measure the gap.** In **Quality audit**, compare expected, loaded and published revenue. The original March snapshot shows ₹2,25,000 against ₹3,00,000 expected. Save the audit.
3. **Test validation.** Import `samples/errors.csv` once. Expect a duplicate ID, a quantity or amount mismatch and an unknown store or SKU. All three rows should be rejected.
4. **Restore coverage.** Import `samples/march.csv`. Expect 500 accepted rows. Orchard now has 5,000 transactions. A repeated import should leave the totals unchanged.
5. **Check the report independently.** The loaded sales now match the reference, but the original report still shows ₹2,25,000. A green coverage indicator can coexist with a report marked **Review**.
6. **Publish once.** Go to **Reports → Publish snapshot** after reviewing the totals. Return to **Quality audit**. Confirm all three months show **Matches** and save the new audit.
7. **Close the loop.** Record the correction in the ticket. Preview the new customer report and explain the impact in plain language.

| March checkpoint | Expected | Loaded | Latest report |
|---|---:|---:|---:|
| Before correction | ₹3,00,000 | ₹2,25,000 | ₹2,25,000 |
| After CSV import | ₹3,00,000 | ₹3,00,000 | ₹2,25,000 |
| After publication | ₹3,00,000 | ₹3,00,000 | ₹3,00,000 |

**Why 99.94% can coexist with 100% coverage.** All 5,000 expected transactions are present. Import acceptance counts the three rejected attempts too, so it is 5,000 ÷ 5,003. The two metrics answer different questions.

**Example customer update**

> We found 500 transactions missing from the March feed. After restoring them, we verified March revenue of ₹3,00,000, up ₹75,000 from the previous report. The corrected report is available in the portal. Please use the latest version for your monthly review.

Use that wording only after confirming the corrected version is available. The underlying cause of the missing feed still requires investigation.

<a id="service"></a>
## 6. Service desk handbook

![Orchard service portal showing delivery and support information for the selected account](docs/portal.png)

| Open this page | Use it to answer |
|---|---|
| **Overview / Demo sales** | Which customer, period, metric and product are affected? |
| **Customer profile** | Who owns the account? What deliverables, targets and business-plan milestones apply? |
| **Knowledge & SOPs** | Which procedure and prior resolution should the analyst check? |
| **Support** | Who owns the ticket, how urgent is it and what evidence is available? |
| **Service portal** | What reports and case updates can the customer access? |
| **Changes** | Who requested, reviewed and implemented a process or product change? |
| **Service KPIs** | Which service commitments are being missed? |
| **Notifications / Activity** | What needs attention and what happened earlier? |

### Triage a new request

| Request | First check | Evidence to retain |
|---|---|---|
| Data discrepancy | Compare the same customer, dates, units and source coverage | Batch ID, rejected rows, variance and audit |
| Report or extract | Check the latest snapshot, requested format and deadline | Version, totals and publication time |
| Product issue | Reproduce with the same role and filter selection | Steps, expected behaviour and observed result |
| Process change | Compare the request with the contract and SOP | Owner, decision, due date and validation |

Move an active case to **Investigating**. Keep diagnostic notes internal. Record the confirmed cause, corrective action and preventive check before marking it **Resolved**. The customer can close or reopen a resolved case. If a deadline is at risk, escalate with the impact, owner and next update time.

### Read service indicators consistently

- **CSAT** is the percentage of eligible responses rated 4 or 5.
- **On-time delivery** compares deliveries made by the deadline with expected deliveries. A missing delivery counts as late in the historical simulation.
- **Resolution SLA** measures eligible cases resolved within the agreed deadline.
- **Data quality** measures coverage, matched fields, import acceptance and freshness separately.

Keep the simulated historical KPI period separate from current tickets. A resolved ticket today does not rewrite a historical performance series.

<a id="delivery"></a>
## 7. Reports, scheduling and email

### Choose a deliverable

| Need | Where to go | Output |
|---|---|---|
| Reusable historical selection | Sales analytics | Filtered export for the selected source |
| Research study | Research lab | Excel, CSV or browser print to PDF |
| Reconciliation evidence | Quality audit | Excel audit export |
| Versioned simulated customer report | Reports | XLSX, PDF, PPTX or CSV |
| Customer message with a report | Email Centre | Published PDF, XLSX or PPTX attachment |

**Publishing and sending are separate actions.** Manual publication creates a snapshot in the customer portal. The first authenticated customer download provides evidence of access. It cannot tell you whether the customer read the file.

### How scheduled publication works

```mermaid
flowchart TD
    T["Daily IST schedule reached"] --> Q{"Reference checks pass?"}
    Q -->|No| H["Hold and investigate"]
    Q -->|Yes| D{"Published totals changed?"}
    D -->|No| S["Skip duplicate publication"]
    D -->|Yes| P["Publish a new snapshot"]
    P --> K["Record dispatch with a unique key"]
    K --> V["Preview or permitted delivery"]
```

The monitor checks while it is running. It makes one scheduled decision per local day. There is no automatic backfill for missed days. After a hold, review the correction manually or wait for the next scheduled decision. A sleeping web service can miss a deadline.

### Preview a customer email

1. Open **Email Centre → Compose email**. Choose the customer again in the form.
2. Enter the recipients, subject and message. Check CC and BCC for duplicates.
3. Under **Report attachments**, select a published report belonging to that customer. Tick PDF, XLSX or PPTX. The current form accepts existing snapshots only. There is no arbitrary file upload.
4. Save a draft or choose **Preview**. Check the greeting, numbers, recipients and report version.
5. Review **Email history** for manual messages and **Automated email audit** for previews and dispatches. A preview has not been sent.

<details>
<summary><strong>Optional Gmail delivery on your laptop</strong></summary>

Stop the previous server and monitor. Use an initialized local database and a terminal that can accept hidden input.

```powershell
& .\.venv\Scripts\python.exe start_connected.py
```

Enter the authorized Gmail address and App Password at the prompts. The startup check authenticates without sending. Open [Email Centre](http://127.0.0.1:8097/email/) after signing in. Staff must enable sending, save the control, preview the message and confirm the send. For the first test, use only your own address and synthetic data.

Automation defaults to preview. The optional `--self-automation` flag routes new automated messages to the authenticated sender when enabled. SMTP acceptance cannot guarantee inbox placement. Keep credentials out of Git, logs and screenshots.

[Connected launcher and delivery controls](docs/PUBLIC_DEPLOYMENT.md)

</details>

<a id="bi"></a>
## 8. Power BI Desktop

The editable [Power BI project](PowerBI/RetailIQ.pbip) contains **5 pages, 23 visuals and 13 embedded tables**. The embedded aggregates let you move the project without importing raw customer identifiers.

1. Keep the report, semantic model and PBIP file together. Open `PowerBI/RetailIQ.pbip` in Power BI Desktop.
2. Choose **Refresh** and clear filters. On Olist, check **99,441 orders → 96,470 comparable → 89,936 on time**.
3. Apply the [ES case filters](#olist) and compare the results with the web dashboard. Restore the full range.
4. Inspect the other four pages. Their study charts use independent tables, so cross-filtering between those tables is intentionally disabled.
5. Choose **File → Save As** to create `PowerBI/RetailIQ.pbix` locally. Reopen the saved copy and repeat the totals check.

A project structure check does not verify the rendered visuals. See the [Power BI guide](PowerBI/README.md) for the alternate Power Query procedure.

<a id="architecture"></a>
## 9. Architecture and code map

```mermaid
flowchart TB
    B["Browser · analyst or customer"] --> W["Django views, templates and React"]
    W --> A["Historical analytics"]
    A --> R["Precomputed retail studies"]
    W --> C["Customer operations"]
    C --> DB[("SQLite locally or PostgreSQL on Neon")]
    M["Scheduled monitor"] --> DB
    M --> E["Dispatch records and previews"]
    C --> P["Snapshot exports"]
    P --> F["PDF, spreadsheet, slides or CSV"]
    W -. "Optional local drafts" .-> O["Ollama"]
    W -. "Confirmed connected mode" .-> G["Gmail SMTP"]
    R -. "Embedded aggregates" .-> BI["Power BI Desktop"]
```

| Layer | Implementation | Start reading here |
|---|---|---|
| Web and authentication | Python, Django, REST framework, session authentication | [Routes](config/urls.py) · [Settings](config/settings.py) |
| Interface | React, JavaScript, Django templates | [Workspace](app.jsx) · [Sidebar](templates/rail.html) |
| Research | Precomputed summaries, Python analytics and study-specific filters | [Research lab](retail/lab.py) · [Research records](retail/research.py) |
| Data and support | SQLite or PostgreSQL, Django ORM | [Models](retail/models.py) · [Operations](retail/services.py) |
| Reports | openpyxl, XlsxWriter, ReportLab and python-pptx | [Report generation](retail/reports.py) |
| Communication | Staff-only composition, recipient validation and dispatch history | [Email views](retail/email_views.py) · [Mail delivery](retail/mailing.py) |
| Hosting | Docker, Gunicorn, WhiteNoise, Render and Neon | [Dockerfile](Dockerfile) · [Public startup](deploy/start_public.py) |

**Useful routes** · [Research lab](https://retailiq-demo-1gr1.onrender.com/lab/) · [Datasets](https://retailiq-demo-1gr1.onrender.com/datasets/) · [Quality audit](https://retailiq-demo-1gr1.onrender.com/quality/) · [Service portal](https://retailiq-demo-1gr1.onrender.com/portal/) · [Email Centre](https://retailiq-demo-1gr1.onrender.com/email/). Sign in first. Access depends on the account.

The root application is the maintained entry point. Archived phase folders preserve earlier iterations. Run commands from the root to avoid starting a different edition.

<a id="deploy"></a>
## 10. Hosting on Render and Neon

[Hosted application](https://retailiq-demo-1gr1.onrender.com/) · [Health check](https://retailiq-demo-1gr1.onrender.com/healthz/) · [Blueprint](render.yaml) · [Deployment instructions](docs/PUBLIC_DEPLOYMENT.md)

For a separate deployment, provision a dedicated empty PostgreSQL database, connect the repository to Render and review the Docker blueprint before creating the service. Keep secrets in the hosting environment. Never upload your local SQLite file, inbox, Gmail credentials or customer exports.

| Setting | Purpose |
|---|---|
| `RETAILIQ_PUBLIC=1` | Enables hosted settings and public bootstrap checks |
| `DATABASE_URL` | Private PostgreSQL connection URL for the hosted demo |
| `SECRET_KEY` | Stable, randomly generated Django signing secret |
| `PUBLIC_ANALYST_PASSWORD` | Unique initial analyst password of at least 16 characters, subject to validation |
| `RETAILIQ_EMAIL_LOCK=1`, `RETAILIQ_SEND=NO` | Keep external email disabled |
| `RETAILIQ_DISPATCH_MODE=preview` | Record automated previews |
| `RETAILIQ_PUBLIC_MONITOR=1` | Start the monitor alongside the web process |

The Docker command is `python deploy/start_public.py`. Startup applies migrations, initializes a fresh synthetic database or retains an existing demo, collects static files and runs Django checks. Gunicorn then listens on the assigned port. Check `/healthz/` and open the sign-in page.

**Returning deployment** changing the initial password variable does not overwrite an existing account. Use the authenticated password-change page when signed in. Keep the hosted database separate from the laptop database.

<a id="verify"></a>
## 11. Verification and release checklist

Use a clean local shell and a disposable test environment. Do not point test commands at the hosted database.

```powershell
$py = (Resolve-Path ".\.venv\Scripts\python.exe").Path
& $py manage.py check
& $py manage.py makemigrations --check --dry-run
& $py manage.py test retail
& $py verify_local.py
```

| Check | What a pass demonstrates |
|---|---|
| Django check and migration check | No reported system errors or uncommitted model changes requiring migrations |
| Retail tests | The tested workflows passed against an isolated test database |
| Local SMTP and PDF | A local test message contains a PDF. Gmail delivery remains untested by this check |
| Docker | Read engine, Compose and container results separately. A skipped container test is still unverified |
| Ollama | A local model produced a draft. The analyst must verify every figure and proposed cause |
| Power BI | Project assets and reference totals are present. Desktop rendering needs the manual check above |

Optional checks include `python verify_local.py --postgres` with a locally cached PostgreSQL 16 image. Use `ollama list` to check installed models and `RETAILIQ_PREFERRED_MODEL` to prefer a specific one. Calculated summaries remain available when local generation is unavailable.

### Before sharing the demo

- [ ] Sign in and switch between two historical datasets. Confirm filters and units update.
- [ ] Reproduce the Olist counts and export a filtered result.
- [ ] Check that a customer cannot access another account’s report.
- [ ] Reconcile Orchard in a disposable demo and verify the latest snapshot.
- [ ] Open the downloaded report and compare its totals with the audit.
- [ ] Preview a message and confirm the hosted sending control is locked.
- [ ] Verify the public health endpoint, sign out and confirm protected pages require login.

<a id="help"></a>
## 12. Troubleshooting

| Symptom | What to check first |
|---|---|
| `No pyvenv.cfg file` | A moved or stale Python environment may still be referenced by `$py`. Recreate a virtual environment in a new folder and point `$py` to its interpreter. |
| Launcher asks for `--original` | The offline copy launcher needs an earlier installation. For a new clone, use [Quick start](#start). |
| Port 8097 is busy | Stop the previous server and its monitor before switching launchers. |
| Empty chart or 100% share | Clear filters, check the period and reapply one filter at a time. |
| File already processed | Review batch history. Compare accepted and rejected counts before attempting another import. |
| Coverage is 100% but the report says Review | Compare the published version with current sales, units and orders. Publish only after validation. |
| A report is missing in email | Confirm the customer and publish a snapshot for that account. A local file cannot be attached directly. |
| Sending control is disabled | Hosted and offline editions lock delivery. Use the connected laptop launcher for authorized manual sending. |
| Render reports missing startup settings | Check the public flag, database URL and signing key in Render. The analyst password serves a different purpose. |
| Static collection fails with a permission error | Confirm the running Docker image creates `/app/collected` and checks write access as `studio`. |
| A scheduled report was missed | Check the IST schedule, monitor uptime, previous decision and audit state. Review manually after downtime. |

<a id="sources"></a>
## 13. Data sources and scope

| Study | Source and use |
|---|---|
| Olist Brazil | [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · orders, delivery and reviews · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for derived summaries |
| UCI Online Retail II | [Daqing Chen, UCI Machine Learning Repository](https://doi.org/10.24432/C5CG6D) · purchases, credits and retention · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Walmart Forecasting | [Training data copy](https://www.kaggle.com/datasets/aslanahmedov/walmart-sales-forecast) · store and weekly comparisons |
| Instacart Market Basket | [Prior and train orders](https://www.kaggle.com/datasets/yasserh/instacart-online-grocery-basket-analysis-dataset) · product pairs and repeat purchases |
| The Complete Journey | [dunnhumby transaction data copy](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey) · baskets, promotions and brand types |

Check the original providers’ terms before redistributing or commercially reusing third-party data. The studies have different currencies, periods, definitions and populations. Combining their sales into a single total would be misleading.

RetailIQ is an independent portfolio project. It uses historical summaries and simulated customer operations. It has no live merchant feed or connection to proprietary NIQ, CSO or MSD systems. Demonstrated workflow results describe the application and sample data.

**Further reading** · [Case study](docs/CASE.md) · [Methods and data preparation](docs/EDGE_REFERENCE.md) · [Operations reference](docs/OPERATIONS.md) · [Release handoff](docs/HANDOFF.md) · [Power BI](PowerBI/README.md) · [Public deployment](docs/PUBLIC_DEPLOYMENT.md)

Use this README for the current launch commands. Some reference documents retain setup notes for earlier releases.

[Back to the three-minute tour](#tour)
