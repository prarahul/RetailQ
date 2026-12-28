"""Offline readiness checks. No package downloads, remote Git actions or live SMTP."""
import json,os,base64,gzip,subprocess,shutil,threading,smtplib,socketserver
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser
from pathlib import Path
from http.client import HTTPConnection, HTTPException
from concurrent.futures import ThreadPoolExecutor
import re,io,zipfile

def save_mail(root,body,name):
    folder=root/'LocalInbox'
    folder.mkdir(exist_ok=True)
    path=folder/(name+'.eml')
    path.with_suffix('.part').write_bytes(body)
    path.with_suffix('.part').replace(path)

class Capture(socketserver.StreamRequestHandler):
    # One connection per loopback smoke test. No forwarding.
    def handle(self):
        self.request.settimeout(5)
        self.wfile.write(b'220 localhost ready\r\n')
        for _ in range(12):
            line=self.rfile.readline(2048)
            if not line:return
            cmd=line.split()[0].upper()
            if cmd==b'QUIT':
                self.wfile.write(b'221 bye\r\n')
                return
            if cmd==b'DATA':
                self.wfile.write(b'354 enter message\r\n')
                body=bytearray()
                while len(body)<200000:
                    item=self.rfile.readline(4096)
                    if not item:return
                    if item==b'.\r\n':break
                    body.extend(item[1:] if item.startswith(b'..') else item)
                else:return
                self.server.body=bytes(body)
            self.wfile.write(b'250 localhost\r\n')

def inbox(root):
    from reportlab.pdfgen.canvas import Canvas
    data=io.BytesIO()
    c=Canvas(data);c.drawString(48,780,'RetailIQ | Offline delivery check');c.save()
    msg=EmailMessage()
    msg['From']='analyst@example.invalid'
    msg['To']='inbox@example.invalid'
    msg['Subject']='RetailIQ local inbox check'
    msg.set_content('This test stays on this computer. No Gmail connection was used.')
    msg.add_attachment(data.getvalue(),maintype='application',subtype='pdf',filename='test.pdf')
    with socketserver.TCPServer(('127.0.0.1',0),Capture) as server:
        server.timeout=6
        t=threading.Thread(target=server.handle_request,daemon=True)
        t.start()
        with smtplib.SMTP(*server.server_address,timeout=6) as smtp:smtp.send_message(msg)
        t.join(7)
        parsed=BytesParser(policy=policy.default).parsebytes(server.body)
        if next(parsed.iter_attachments()).get_payload(decode=True)!=data.getvalue():raise ValueError('Attachment mismatch')
        save_mail(root,server.body,'test')
    return 'Local SMTP and PDF verified. Gmail is disconnected.'

def bi(root):
    folder=root/'PowerBI'
    pages=folder/'RetailIQ.Report/definition/pages'
    order=json.loads((pages/'pages.json').read_text())['pageOrder']
    visuals=list(pages.glob('*/visuals/*/visual.json'))
    if len(order)!=5 or len(visuals)!=23:raise ValueError('Unexpected layout')
    for item in visuals:json.loads(item.read_text(encoding='utf8'))
    model=json.loads((folder/'RetailIQ.SemanticModel/model.bim').read_text(encoding='utf8'))
    tables=model['model']['tables']
    if len(tables)!=13:raise ValueError('Table count')
    for table in tables:
        code=table['partitions'][0]['source']['expression'][1]
        content=gzip.decompress(base64.b64decode(''.join(re.findall('"([^"]+)"',code))))
        if not content or (table['name']=='Olist' and content.splitlines()!=(folder/'Olist.csv').read_bytes().splitlines()):raise ValueError('Model mismatch')
    pbix=folder/'RetailIQ.pbix'
    if pbix.exists():
        with zipfile.ZipFile(pbix) as z:
            if z.testzip() or 'DataModel' not in z.namelist():raise ValueError('Check PBIX')
        return 'PBIX container and data model found. Confirm totals in Desktop.'
    return '5 pages, 23 visuals and 13 embedded tables verified. Save RetailIQ.pbip as RetailIQ.pbix in Desktop.'

def ollama(root):
    os.environ.pop('RETAILIQ_MODEL', None)
    def call(endpoint, payload=None):
        c = HTTPConnection('127.0.0.1', 11434, timeout=180 if endpoint=='generate' else 8)
        try:
            c.request('POST' if payload else 'GET', '/api/'+endpoint,
                      json.dumps(payload) if payload else None, {'Content-Type':'application/json'})
            response = c.getresponse()
            if response.status != 200:
                raise ValueError('Model unavailable')
            return json.loads(response.read(2000000))
        finally:
            c.close()
    try:
        models = call('tags')['models']
    except (OSError, ValueError, KeyError, HTTPException):
        return 'Start Ollama on 127.0.0.1:11434 and retry. Calculated summaries active.'
    preferred = os.getenv('RETAILIQ_PREFERRED_MODEL') or 'llama3:8b'
    failures = []
    for m in sorted(models, key=lambda m:(m.get('name') != preferred, m.get('size',0))):
        name = m.get('name','')
        if not name or 'cloud' in name.lower() or not m.get('size'):
            continue
        try:
            info = call('show', {'model':name})
            if info.get('remote_host') or info.get('remote_model') or 'completion' not in info.get('capabilities',[]):
                continue
            result = call('generate',dict(model=name,prompt='Reply with the word ready.',stream=False,
                                         options={'num_predict':32,'num_ctx':2048}))
            if result.get('response','').strip():
                os.environ['RETAILIQ_MODEL'] = name
                return 'Local generation verified with '+name
            failures.append('empty reply')
        except TimeoutError:
            return 'Ollama timed out. Warm the model locally and retry. Calculated summaries active.'
        except (OSError, ValueError, HTTPException):
            failures.append('model unavailable')
        if len(failures)>=2:
            break
    return ('Generation failed' if failures else 'No compatible installed local model')+'. Calculated summaries active.'

def invoke(cmd,root,timeout=12,env=None):
    return subprocess.run(cmd,cwd=root,env=env,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=True).stdout.strip()

def local_docker(root):
    env = dict(os.environ, STUDIO_HOST='localhost', PGPASSWORD='check-only', RETAILIQ_SECRET='check-only')
    for key in list(env):
        if key.startswith(('COMPOSE_', 'DOCKER_')) and key not in ('DOCKER_CONFIG','DOCKER_CONTEXT'):
            env.pop(key,None)
    endpoint = invoke(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],root,env=env)
    if not endpoint.startswith(('npipe:////./pipe/', 'unix:///')):
        raise ValueError('Use a local Docker Desktop context.')
    env.pop('DOCKER_CONTEXT',None)
    def run(*args, timeout=30, extra=None):
        return invoke(['docker','--host',endpoint,*args],root,env={**env,**(extra or {})},timeout=timeout)
    return run

def docker(root):
    if not shutil.which('docker'):
        return 'Docker CLI unavailable.'
    stage = 'local context'
    try:
        run = local_docker(root)
        stage = 'engine connection'
        version = run('version','--format','{{.Server.Version}}')
        stage = 'Compose configuration'
        run('compose','-f','compose.yaml','--project-name','retailiqoffline','config','--quiet')
        stage = 'cached image inventory'
        images = run('image','ls','--format','{{.Repository}}:{{.Tag}}').splitlines()
        result = f'Engine {version} and Compose checked. '
        if 'retailiq:latest' not in images:
            return result+'No cached retailiq:latest. Container test skipped.'
        stage = 'cached Django container'
        run('run','--pull=never','--rm','--network','none','retailiq:latest','python','manage.py','check',timeout=90)
        return result+'Cached Django container passed.'
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return f'Docker failed at {stage} ({type(exc).__name__}). Check Docker Desktop and docker context show.'

def git(root):
    if not shutil.which('git'):return 'Git CLI unavailable. The source files are included.'
    if not (root/'.git').is_dir():
        invoke(['git','init','-b','main'],root)
        files=json.loads((root/'release-files.json').read_text())
        if any(Path(x).is_absolute() or '..' in Path(x).parts or x.endswith(('.sqlite3','.eml','.pbix','.env')) for x in files):raise ValueError()
        invoke(['git','add','--','release-files.json',*files],root,30)
        invoke(['git','-c','user.name=RetailIQ Local','-c','user.email=offline@example.invalid','-c','commit.gpgsign=false','commit','-m','RetailIQ offline release'],root,30)
    rev=invoke(['git','rev-parse','--short','HEAD'],root)
    return 'Local Git snapshot '+rev+'. No push performed.'

def setup(root):
    tasks={'Power BI':bi,'Local email':inbox,'Ollama':ollama,'Docker':docker,'Git':git}
    def test(pair):
        label,task=pair
        try:value=task(root)
        except Exception as ex:
            value='Unavailable or check failed ('+type(ex).__name__+').'
            if label=='Ollama':value+=' Calculated summaries active.'
        print(label,'-',value,flush=True)
        return label,value
    with ThreadPoolExecutor(5) as pool:results=dict(pool.map(test,tasks.items()))
    (root/'local-status.json').write_text(json.dumps(results),encoding='utf8')
    return results
