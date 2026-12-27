"""Run an isolated Phase 1 copy alongside the original Windows demo."""
import argparse,os,sqlite3,subprocess,sys,threading,webbrowser
from pathlib import Path
root=Path(__file__).resolve().parent
args=argparse.ArgumentParser()
args.add_argument('--original',type=Path,default=root.parent)
args.add_argument('--scale',action='store_true')
args.add_argument('--check-only',action='store_true')
opts=args.parse_args()
original=opts.original.resolve()
if original==root or not (original/'.env').is_file() or not (original/'db.sqlite3').is_file():
 sys.exit('Provide --original followed by the existing RetailIQ folder containing .env and db.sqlite3.')
os.chdir(root)
for line in (original/'.env').read_text().splitlines():
 k,_,v=line.partition('=')
 if k in {'DEMO_PASSWORD','SECRET_KEY'}:os.environ[k]=v
if not os.getenv('DEMO_PASSWORD'):sys.exit('Missing original DEMO_PASSWORD.')
os.environ.pop('PGHOST',None)
os.environ['RETAILIQ_SCALE']='1' if opts.scale else '0'
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
if not opts.scale and not Path('db.sqlite3').exists():
 from contextlib import closing
 temp=root/'copy.tmp'
 with closing(sqlite3.connect((original/'db.sqlite3').as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(temp)) as dest:
  if not src.execute("select 1 from django_migrations where app='retail' and name='0002_change'").fetchone():
   sys.exit('Original database requires migration 0002_change.')
  src.backup(dest)
  if dest.execute('pragma integrity_check').fetchone()[0]!='ok':sys.exit('Copy check failed')
 temp.rename(root/'db.sqlite3')
def run(*args):
 subprocess.run([sys.executable,'manage.py',*args],check=True)
run('migrate','--noinput')
if opts.scale:run('seed','--scale')
run('phase1')
run('check')
if not opts.check_only:
 print('Sign in as analyst using your original demo password.',flush=True)
 threading.Timer(3,lambda:webbrowser.open('http://127.0.0.1:8010/operations/')).start()
 run('runserver','127.0.0.1:8010','--noreload')
