import time
from django.core.management.base import BaseCommand
from django.core.management import call_command
from retail.real import ROOT,digest,SOURCES
import json,gzip

class Command(BaseCommand):
    help='Watch supplied local ZIP files for new versions. Run one watcher only.'
    def add_arguments(self,p):
        p.add_argument('--once',action='store_true')
    def handle(self,*args,**opts):
        while True:
            for key in SOURCES:
                path=ROOT/'raw'/(key+'.zip')
                if not path.exists():continue
                try:
                    h=digest(path)
                    with gzip.open(ROOT/'cubes'/(key+'.gz')) as f:
                        stale=json.load(f)['hash']!=h
                    study=ROOT/('study.json' if key=='olist' else key+'-study.json')
                    if stale or not study.exists() or json.loads(study.read_text())['hash']!=h:
                        call_command('refresh_study',source=key)
                except Exception as e:
                    if opts['once']:raise
                    self.stderr.write(f'{key} refresh failed: {type(e).__name__}')
            if opts['once']:return
            time.sleep(3600)
