# RetailIQ Phase 2 • Data quality

Use the new phase2_start.py launcher only. The earlier guides describe older releases. Keep this extracted Phase2 directory beside Phase1 inside your original project. Stop the Phase 1 development server. From the original root in PowerShell:

    .\.venv\Scripts\python.exe -m pip install -r .\Phase2\requirements.txt
    .\.venv\Scripts\python.exe .\Phase2\phase2_start.py

Use http://127.0.0.1:8020/quality/ with analyst and the existing original demo password. The launcher reads the original .env and backs up Phase1/db.sqlite3 into a separate local Phase2/db.sqlite3 on the first run only. Migration 0004 adds audit history. Later changes in either copy do not sync. Do not publish the database or .env. Run with --scale only if Phase1/scale.sqlite3 already exists. Stop with Ctrl+C.

## Orchard verification
After importing errors.csv and march.csv in Phase 1 expect 5,000 accepted, 3 rejected, 99.94% acceptance, 100% coverage, zero missing and zero INR variance. A review warning can still appear when the customer publication predates the late feed. Compare monthly totals, open Workspace and select the same customer, then Reports → Publish snapshot only after verifying the figures. Return to /quality/ and refresh. Save an audit to record the revised status. A saved audit does not close customer tickets. Repeated uploads are blocked.

## Controls and boundaries
- Reference coverage compares received IDs with the deterministic synthetic generator. Matched accuracy compares date, SKU, store, units and INR for matching IDs. This is a demo control, not an independent external feed. Real data would require an approved source manifest.
- Acceptance is accepted divided by accepted plus rejected attempts across recorded batches. Date lag is measured at the fixed demo cutoff, not against today's date. A full last day alone does not establish coverage.
- Daily sales warnings use the previous 7 to 14 observed days. A difference must exceed both 25% of the rolling median and four scaled median absolute deviations. Normal shifts in volume can be flagged. Missing days are checked through missing IDs.
- Quality-page CSV imports reuse the transactional validation service and store an audit. Save audit creates or updates an open P2 support case for missing, unexpected or changed rows. Rejected import rows trigger the original P3 workflow. The legacy Workspace importer does not save an audit automatically. Billing or publishing is never triggered by an audit.
- The staff-only Excel export reflects current data and includes Summary, Monthly, Exceptions, Rejections and Outliers. History stores summary metrics only. An audit does not automatically determine root cause or apply repairs.
- The existing Phase 1 operations page has a Quality audit link. This local demo uses SQLite. No production deployment or PostgreSQL verification is included.

19 automated tests passed on Linux with SQLite, including missing-feed detection, corrected totals, stale report detection, access controls and spreadsheet export. Chromium login, Save audit and Excel download were exercised locally. Windows launch remains to be verified.
