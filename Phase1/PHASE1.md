# RetailIQ 2.0 · Phase 1
Use the PowerShell window in the existing demo folder. Extract this package to a NEW Phase1 subfolder next to manage.py. Keep the original .env and SQLite files private. The launcher reads the original demo password and copies the SQLite database once. Changes made after this point stay in their own copy. No deployment or external emails are involved.

Run from the original project directory with Python 3.12 and the already installed dependencies.

    .\.venv\Scripts\python.exe .\Phase1\phase1_start.py

Go to http://127.0.0.1:8010/operations/ and use analyst with your existing password. The original demo remains available via launch.py at port 8000. Stop the other server first to avoid sharing login cookies between local ports. To return to the original, stop Phase 1 with Ctrl+C and run the original launch.py. Do not commit or share the populated folder.

The operations page shows synthetic service performance with live sales breakdowns. Records opens the Django admin. Historical tables are read-only in admin. The original Support tab continues to use live cases. Synthetic employees do not have sign-in accounts. Existing integer store and SKU keys are checked against the new catalog by the phase1 command. They are not converted into database foreign keys.

## Separate full dataset
Stop the server first and run the following from the same original folder. This builds Phase1/scale.sqlite3 using the original scale generator on first use. Allow several minutes. Future launches reuse that database.

    .\.venv\Scripts\python.exe .\Phase1\phase1_start.py --scale

The normal copy has 2,000 historical tickets, 1,000 daily delivery records, 400 ratings, 1,000 incident analyses and 100 archived changes per client. Scale mode has five clients. Both use 15 states, 100 cities, 1,000 outlets, 50 brands, 15 categories, 500 products and 30 staff profiles in five departments. These are synthetic relationships, not observed market results. Current sales in a small demo cover only a subset of the catalog.

## Verification
From the original directory run:

    .\.venv\Scripts\python.exe .\Phase1\manage.py test retail --noinput

The original README describes the first release only. Phase 1 adds migration 0003_operations, synthetic records, validation and staff reporting. Original seed and launch scripts alone do not populate the operations tables. This package targets local SQLite. PostgreSQL, Docker and Power BI are outside this verification.
