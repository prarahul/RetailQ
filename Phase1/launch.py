import os, sys, subprocess, secrets, webbrowser, threading
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)


def run(*args):
    subprocess.run([sys.executable, "manage.py", *args], check=True)


env = Path(".env")
if not env.exists():
    with env.open("x") as f:
        for key in ["SECRET_KEY", "PGPASSWORD", "DEMO_PASSWORD"]:
            print(
                key + "=" + secrets.token_urlsafe(12 if key == "DEMO_PASSWORD" else 48),
                file=f,
            )
for line in env.read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ[k] = v
run("migrate")
run("seed")
print("Local demo users: analyst, orchard, harbour")
print("Shared demo password:", os.environ["DEMO_PASSWORD"], flush=True)
threading.Timer(3, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
run("runserver", "127.0.0.1:8000", "--noreload")
