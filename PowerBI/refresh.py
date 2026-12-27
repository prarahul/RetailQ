"""Refresh the Olist Power BI fact table from the bundled historical aggregate."""
import sys,os,csv
from pathlib import Path
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from retail.history import stats
s,_,frame,dims,metrics=stats('olist',{})
with (folder/'Olist.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    out=csv.writer(fp)
    out.writerow(['MonthStart']+dims[1:]+metrics)
    for row in frame.itertuples(index=False,name=None):
        out.writerow([row[0]+'-01',*row[1:4],f'{row[4]/100:.2f}',*row[5:]])
print('Exported', len(frame), 'aggregate rows',s['cards'][:2])
import subprocess
subprocess.run([sys.executable,str(folder/'make_project.py')],check=True)
