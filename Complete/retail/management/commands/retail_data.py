from django.core.management.base import BaseCommand,CommandError
from retail.real import SOURCES,ROOT,refresh,source_url

class Command(BaseCommand):
    help='Check all five local archives and refresh changed sources'
    def add_arguments(self,p):
        p.add_argument('--folder',default=ROOT/'raw')
        p.add_argument('--download',action='store_true')
        p.add_argument('--source',choices=SOURCES)
    def handle(self,*args,**opts):
        failed=[]
        for k in ([opts['source']] if opts['source'] else SOURCES):
            self.stdout.write('Checking '+k+' ...')
            try:
                self.stdout.write(refresh(k,opts['folder'],opts['download']))
            except Exception as e:
                failed.append(k)
                self.stderr.write(f'{k}: {e}. Check {source_url(k)} and supply {k}.zip.')
        if failed: raise CommandError('Previous summaries retained for '+', '.join(failed))
