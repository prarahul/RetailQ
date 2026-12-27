from django.core.management.base import BaseCommand
from django.core.management import call_command
from retail.real import ROOT,SOURCES
from retail import studies,research
import subprocess,sys

class Command(BaseCommand):
    help='Rebuild a study from a local ZIP and regenerate the BI report.'
    def add_arguments(self,p):
        p.add_argument('--source',choices=[*SOURCES,'all'],default='olist')
        p.add_argument('--download',action='store_true')
    def handle(self,*args,**opts):
        keys=list(SOURCES) if opts['source']=='all' else [opts['source']]
        for k in keys:
            call_command('retail_data',source=k,download=opts['download'])
            if k=='olist':research.build(ROOT/'raw/olist.zip')
            else:studies.build(k)
        script='refresh.py' if 'olist' in keys else 'make_project.py'
        subprocess.run([sys.executable,str(ROOT.parent/'PowerBI'/script)],check=True)
