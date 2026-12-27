import json,gzip
from django.core.management.base import BaseCommand,CommandError
from retail.cubes import save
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
                result=refresh(k,opts['folder'],opts['download'])
                self.stdout.write(result)
                dest=ROOT/'cubes'/(k+'.gz')
                if not dest.exists() or json.loads(gzip.decompress(dest.read_bytes()))['hash']!=json.loads((ROOT/(k+'.json')).read_text())['sha256']:
                    save(k,opts['folder'])
            except Exception as e:
                failed.append(k)
                self.stderr.write(f'{k}: {e}. Check {source_url(k)} and supply {k}.zip.')
        if failed: raise CommandError('Check the source and retry for '+', '.join(failed))
