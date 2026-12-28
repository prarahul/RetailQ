"""Run from the project directory. No live mail or database credentials required."""
import argparse
import csv
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
import local_checks as checks

ROOT = Path(__file__).resolve().parent

def pg_test():
    run = checks.local_docker(ROOT)
    run('image','inspect','postgres:16','--format','{{.Id}}')
    name = 'retailiq-test-' + secrets.token_hex(6)
    password = secrets.token_urlsafe(32)
    run('run','--pull=never','--rm','-d','--name',name,'--tmpfs','/var/lib/postgresql/data',
        '-p','127.0.0.1::5432','-e','POSTGRES_PASSWORD','postgres:16',extra={'POSTGRES_PASSWORD':password})
    try:
        for i in range(45):
            try:
                run('exec',name,'pg_isready','-h','127.0.0.1','-U','postgres')
                break
            except subprocess.CalledProcessError:
                time.sleep(1)
        else:
            raise TimeoutError('Postgres startup')
        endpoint = run('port',name,'5432/tcp')
        if not endpoint.startswith('127.0.0.1:') or not endpoint.split(':')[1].isdigit():
            raise ValueError('Expected loopback')
        env = dict(os.environ,PGHOST='127.0.0.1',PGPORT=endpoint.split(':')[1],PGDATABASE='postgres',
                   PGUSER='postgres',PGPASSWORD=password,RETAILIQ_SCALE='0',RETAILIQ_SEND='NO',DEBUG='1')
        for key in list(env):
            if key.startswith(('SMTP_','REPORT_TO_')) or key in ('STUDIO_HOST','RETAILIQ_LOCAL','RETAILIQ_MODEL','EMAIL_BACKEND'):
                env.pop(key)
        subprocess.run([sys.executable,'manage.py','test','retail','--noinput'],cwd=ROOT,env=env,check=True)
    finally:
        run('stop',name,timeout=45)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--postgres',action='store_true',help='Run tests on a temporary local postgres:16 container')
    opts=parser.parse_args()
    os.environ.update(RETAILIQ_LOCAL='1', RETAILIQ_SEND='NO')
    errors=[]
    def probe(label,action):
        try:
            result=action()
            print(label,'-',result or 'passed',flush=True)
        except Exception as exc:
            errors.append(label)
            print(label,'-',type(exc).__name__,'Check local configuration.',flush=True)
    def power():
        msg=checks.bi(ROOT)
        with (ROOT/'PowerBI/Olist.csv').open(encoding='utf-8-sig',newline='') as handle:
            rows=list(csv.DictReader(handle))
        totals=[sum(int(r[k]) for r in rows) for k in ('Orders','Dated deliveries','On time')]
        if totals != [99441,96470,89936]:
            raise ValueError('Olist totals changed')
        return msg+' Orders / dated / on time = '+str(totals)
    def model():
        status=checks.ollama(ROOT)
        if not os.getenv('RETAILIQ_MODEL'):
            errors.append('Ollama')
            return status
        os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
        import django
        django.setup()
        from retail.brief import draft
        for label,facts in [('Sales',{'orders':185,'dated':183,'late':29}),
                            ('Ticket',{'title':'Duplicate ID','status':'Investigating'})]:
            reply=json.loads(draft(facts,'fallback').content)['text']
            if not reply.startswith('Local AI draft'):
                errors.append(label)
                print(label,'- fallback active')
            else:
                print(label,'- review this demo draft:',ascii(reply[:420]))
        return status
    def docker():
        status=checks.docker(ROOT)
        if not status.startswith('Engine '):
            errors.append('Docker')
        return status
    probe('Power BI',power)
    with tempfile.TemporaryDirectory() as temp:
        probe('Local SMTP',lambda:checks.inbox(Path(temp)))
    probe('Docker',docker)
    if opts.postgres:
        probe('Temporary PostgreSQL',pg_test)
    probe('Ollama',model)
    if errors:
        print('Review:',', '.join(errors))
        return 1
    return 0

if __name__=='__main__':
    sys.exit(main())
