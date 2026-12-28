"""Run an isolated offline copy alongside the original Windows demo."""

import argparse, os, sqlite3, subprocess, sys, threading, webbrowser
from pathlib import Path

root = Path(__file__).resolve().parent
args = argparse.ArgumentParser()
args.add_argument("--original", type=Path, default=root.parent)
args.add_argument("--scale", action="store_true")
args.add_argument("--check-only", action="store_true")
opts = args.parse_args()
original = opts.original.resolve()
if (
    original == root
    or not (original / ".env").is_file()
    or not (original / "db.sqlite3").is_file()
):
    sys.exit(
        "Provide --original followed by the existing RetailIQ folder containing .env and db.sqlite3."
    )
os.chdir(root)
for line in (original / ".env").read_text().splitlines():
    k, _, v = line.partition("=")
    if k in {"DEMO_PASSWORD", "SECRET_KEY"}:
        os.environ[k] = v

# Keep this launcher separate from external services and existing deployments.
for name in ("PGHOST", "DATABASE_URL", "RETAILIQ_PUBLIC", "RETAILIQ_EMAIL_LOCK", "RETAILIQ_CONNECTED", "RETAILIQ_DISPATCH_MODE", "STUDIO_HOST", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM", "SMTP_PORT", "RETAILIQ_MODEL"):
    os.environ.pop(name,None)
os.environ.update(RETAILIQ_SEND="NO", RETAILIQ_LOCAL="1", DEBUG="1")
os.environ["RETAILIQ_SCALE"] = "1" if opts.scale else "0"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
filename = "scale.sqlite3" if opts.scale else "db.sqlite3"
source = original / "Edge" / filename
if not source.is_file() or source.stat().st_size == 0:
    source = original / "Pro" / filename
if not source.is_file() or source.stat().st_size == 0:
    source = original / "Studio" / filename
if not source.is_file() or source.stat().st_size == 0:
    source = original / "Historical" / filename
if not source.is_file() or source.stat().st_size == 0:
    source = original / "Complete" / filename
if (not source.is_file() or source.stat().st_size == 0) and not (root / filename).exists():
    sys.exit("No Edge, Pro, Studio, Historical or Complete database found. Start an earlier version first.")
if (root / filename).exists() and (root / filename).stat().st_size == 0:
    (root / filename).rename(root / (filename + ".empty"))
if (root / filename).exists():
    import contextlib

    with contextlib.closing(sqlite3.connect(root / filename)) as existing:
        if not existing.execute("select count(*) from retail_client").fetchone()[0]:
            sys.exit(
                "Empty local database. Extract to a clean folder and start with start_local.py."
            )
if not (root / filename).exists():
    from contextlib import closing

    temp = root / "copy.tmp"
    with closing(
        sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
    ) as src, closing(sqlite3.connect(temp)) as dest:
        if not src.execute(
            "select 1 from django_migrations where app='retail' and name='0005_publicationplan_receipt'"
        ).fetchone():
            sys.exit("Original database requires migration 0005_publicationplan_receipt.")
        print("Copying",source,"into",root,flush=True)
        src.backup(dest)
        if dest.execute("pragma integrity_check").fetchone()[0] != "ok":
            sys.exit("Copy check failed")
    temp.rename(root / filename)


def run(*args):
    subprocess.run([sys.executable, "manage.py", *args], check=True)


run("migrate", "--noinput")
run("check")
from local_checks import setup
setup(root)

if not opts.check_only:
    import socket
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", 8097))
        except OSError:
            sys.exit("Port 8097 is busy. Check whether RetailIQ Local is already running.")
    print("Use your existing analyst login at http://127.0.0.1:8097/", flush=True)
    monitor = subprocess.Popen([sys.executable, "manage.py", "monitor"])
    try:
        threading.Timer(3, lambda: webbrowser.open("http://127.0.0.1:8097/?open=1")).start()
        run("runserver", "127.0.0.1:8097", "--noreload")
    finally:
        if monitor.poll() is None:
            monitor.terminate()
            monitor.wait()
