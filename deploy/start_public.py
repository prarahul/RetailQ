"""Render entry point. Requires a separate hosted database; no local state copied."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent.parent

def main():
    os.chdir(ROOT)
    if os.getenv('RETAILIQ_PUBLIC')!='1' or not os.getenv('DATABASE_URL') or not os.getenv('SECRET_KEY'):
        raise SystemExit('Public mode, database URL and secret key are required.')
    # Always keep outbound delivery disabled on the public portfolio service.
    os.environ.update(RETAILIQ_EMAIL_LOCK='1', RETAILIQ_SEND='NO', RETAILIQ_DISPATCH_MODE='preview')
    for key in ('RETAILIQ_LOCAL','RETAILIQ_CONNECTED','RETAILIQ_SCALE','RETAILIQ_MODEL','SMTP_PASSWORD','SMTP_USER','SMTP_FROM'):
        os.environ.pop(key,None)
    def manage(*args):
        subprocess.run([sys.executable,'manage.py',*args],check=True)
    manage('migrate','--noinput')
    manage('bootstrap_public')
    os.environ.pop('PUBLIC_ANALYST_PASSWORD',None)
    manage('collectstatic','--noinput')
    manage('check')
    children=[]
    def stop(signum,frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    try:
        if os.getenv('RETAILIQ_PUBLIC_MONITOR')=='1':
            children.append(subprocess.Popen([sys.executable,'manage.py','monitor']))
        web=subprocess.Popen([sys.executable,'-m','gunicorn','config.wsgi:application','--bind',
                              '0.0.0.0:'+os.getenv('PORT','8000'),'--workers','1','--threads','2','--timeout','120'])
        children.append(web)
        while all(p.poll() is None for p in children):
            time.sleep(1)
        return 1
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
        for p in children:
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()

if __name__=='__main__':
    sys.exit(main())
