"""Local-only web server with explicitly configured Gmail delivery."""
import argparse
import getpass
import os
from pathlib import Path
import secrets
import smtplib
import socket
import ssl
import subprocess
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parent

def smtp_auth(address, password):
    """Authenticate via TLS without submitting any message."""
    with smtplib.SMTP('smtp.gmail.com', 587, timeout=20) as smtp:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        smtp.login(address, password)

def environment(address, password, automation, secret):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith(('PG', 'SMTP_', 'REPORT_TO_', 'TICKET_TO_', 'SLA_TO', 'DATA_QUALITY_TO')) or key in (
            'DATABASE_URL','STUDIO_HOST','RETAILIQ_LOCAL','RETAILIQ_PUBLIC','RETAILIQ_EMAIL_LOCK','RETAILIQ_MODEL','RETAILIQ_SCALE','RENDER_EXTERNAL_HOSTNAME','DEMO_PASSWORD'
        ):
            env.pop(key, None)
    env.update(
        DJANGO_SETTINGS_MODULE='config.settings', SECRET_KEY=secret, DEBUG='0',
        RETAILIQ_CONNECTED='1', RETAILIQ_SEND='NO',
        RETAILIQ_DISPATCH_MODE='self' if automation else 'preview',
        SMTP_HOST='smtp.gmail.com', SMTP_PORT='587', SMTP_USER=address,
        SMTP_FROM=address, SMTP_PASSWORD=password,
        EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
    )
    return env

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-automation', action='store_true',
                        help='Route newly generated automated messages only to your Gmail address after staff enablement.')
    parser.add_argument('--skip-ai', action='store_true')
    args = parser.parse_args()
    if not (ROOT/'db.sqlite3').is_file() or not (ROOT/'db.sqlite3').stat().st_size:
        raise SystemExit('Run the normal offline launcher first to initialize your database.')
    os.chdir(ROOT)
    with socket.socket() as check:
        try:
            check.bind(('127.0.0.1',8097))
        except OSError:
            raise SystemExit('Stop the other RetailIQ server before continuing.')
    address = input('Gmail address: ').strip()
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError
    # Email validation uses lazy translated messages. Avoid initializing project settings before the safe environment.
    if '@' not in address or not address.lower().endswith('@gmail.com') or any(c.isspace() for c in address):
        raise SystemExit('Enter your personal Gmail address.')
    if not sys.stdin.isatty():
        raise SystemExit('Run from an interactive PowerShell terminal.')
    password = getpass.getpass('Google App Password (hidden): ').replace(' ','')
    if len(password)!=16:
        raise SystemExit('A Google App Password contains 16 characters.')
    try:
        smtp_auth(address,password)
    except (OSError, smtplib.SMTPException):
        raise SystemExit('Gmail authentication failed. Check App Password, account and port 587.')
    print('Gmail authenticated over STARTTLS. No message sent.',flush=True)
    env = environment(address,password,args.self_automation,secrets.token_urlsafe(48))
    os.environ.clear()
    os.environ.update(env)
    import django
    django.setup()
    try:
        validate_email(address)
    except ValidationError:
        raise SystemExit('Invalid sender address.')
    from django.core.management import call_command
    from retail.models import EmailControl, Client
    call_command('migrate',interactive=False)
    if not Client.objects.exists():
        raise SystemExit('Local database has no customer accounts.')
    EmailControl.objects.update_or_create(pk=1, defaults={'enabled':False})
    call_command('check')
    if not args.skip_ai:
        from local_checks import ollama
        print('Ollama:',ollama(ROOT),flush=True)
    print('Enable email manually in Email Centre. Automation: '+os.environ['RETAILIQ_DISPATCH_MODE'],flush=True)
    print('Open http://127.0.0.1:8097/email/ after sign-in.',flush=True)
    monitor = subprocess.Popen([sys.executable,'manage.py','monitor'])
    try:
        threading.Timer(2,lambda:webbrowser.open('http://127.0.0.1:8097/email/')).start()
        subprocess.run([sys.executable,'manage.py','runserver','127.0.0.1:8097','--noreload','--insecure'],check=True)
    finally:
        if monitor.poll() is None:
            monitor.terminate()
            monitor.wait()

if __name__=='__main__':
    main()
