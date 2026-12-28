# RetailIQ handoff

## Local verification

Use the active folder that contains start_local.py, retail/test_email.py and manage.py. Historical phase folders are separate projects. Keep your existing .env, database and virtual environment private. Before restarting, stop the old server and monitor together with Ctrl+C.

In the activated project environment, run the following from the active folder.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test retail
python verify_local.py
```

For a fresh source checkout, install requirements.txt into a Python 3.12 environment first. The test suite creates an isolated database. The offline launcher expects your previous RetailIQ installation with .env and db.sqlite3. Tests and the standalone diagnostic can run independently of it. Do not point tests at production.

### Desktop checks

1. Open Docker Desktop and Ollama. Run `docker context show`, `docker info`, and `ollama list`. The verifier only accepts local pipe or Unix socket contexts. If the model is cold, use `ollama run llama3:8b "Reply ready"` only after confirming that exact name is installed. Review the two demonstration drafts for invented numbers, causes and commitments. Restart the launcher to apply the selected model.
2. For a disposable DB test use `python verify_local.py --postgres` with a locally cached postgres:16 Linux image. It maps a random loopback port, generates a temporary password, uses memory-backed data and stops its test container. No image pull is attempted. The Django container check separately needs a trusted cached retailiq:latest built from this revision. A skipped check is not a runtime pass. The full Compose stack and monitor still need a local deployment check.
3. Open PowerBI/RetailIQ.pbip, refresh, clear all filters and check 99,441 orders, 96,470 dated and 89,936 on time. Check all five pages. Save As PowerBI/RetailIQ.pbix beside the project. Reopen and verify the figures. A ZIP integrity check does not render visuals.
4. In offline mode, run `python manage.py test retail.test_email retail.test_local retail.test_pro` in a fresh terminal without launcher variables. The rejection case deliberately simulates a failed login. Verify a scheduled report in a disposable demo account and check that repeating it produces one dispatch. Do not enable live delivery on a populated demo database. A live Gmail test would require a separate isolated configuration, an approved recipient, no scheduled workers, SMTP_USER, SMTP_PASSWORD (Google App Password), SMTP_FROM, explicit staff enablement and manual confirmation. Do not share credentials. Check delivery and attachment before calling Gmail verified.
5. The workflow under .github/workflows checks the frontend, SQLite, a Docker image and PostgreSQL. It does not deploy. A hosted run requires a push or pull request. Keep it local until publication is intended.

## Interview questions

**How did you spot the reporting error?** The March source and reference both showed ₹3,00,000. The older publication showed ₹2,25,000. I verified the imported batch, published a new snapshot and reconciled the three months. The ₹75,000 difference was a reporting discrepancy.

**How do you prioritize requests?** Check contractual deadlines, affected markets and impact. Assign an owner, record the next update, escalate a blocked investigation and verify the corrected output before closure.

**What does 100% brand share mean?** The numerator and denominator are both measured within the selected dataset. Filtering to a single brand can force 100%. Clear the brand filter to compare competitors within the same market, period and category.

**How would you reply to the customer?** “We found a ₹75,000 difference between the March report and the latest validated sales. The updated snapshot now shows ₹3,00,000. Please use the latest version in the portal and let us know if your extract still differs.”

**What does the historical study establish?** The difference in positive review rates is an association. I would investigate seasonality, product mix and carrier handoffs before assigning a cause. Reviews and orders have different denominators.

**What was automated?** The scheduler holds reports with unresolved data issues. A dispatch key prevents repeated sends for the same event. Test results demonstrate the software workflow. They do not establish a real reduction in resolution time.

## Résumé wording

- Analyzed 99,441 historical Olist orders and identified a 55.93 percentage-point gap in positive review rates between on-time and late deliveries.
- Built a Django and React support simulation with SLA alerts, data reconciliation, scheduled reporting, customer-specific attachments and an audited email workflow.
