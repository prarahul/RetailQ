import json
import os
import subprocess
from unittest.mock import patch
from django.test import SimpleTestCase
import local_checks as checks
from .brief import draft

class Readiness(SimpleTestCase):
    def setUp(self):
        env=patch.dict(os.environ,RETAILIQ_PREFERRED_MODEL='llama3:8b')
        env.start()
        self.addCleanup(env.stop)

    @patch('local_checks.HTTPConnection')
    def test_preferred_model(self, conn):
        response=conn.return_value.getresponse.return_value
        response.status=200
        response.read.side_effect=[b'{"models":[{"name":"small","size":1},{"name":"llama3:8b","size":8}]}',
                                   b'{"capabilities":["completion"]}',b'{"response":"ready"}']
        self.assertIn('verified',checks.ollama(None))
        self.assertEqual(os.environ['RETAILIQ_MODEL'],'llama3:8b')
        self.assertEqual(conn.call_args.kwargs['timeout'],180)

    @patch('local_checks.HTTPConnection')
    def test_remote_model_is_skipped(self, conn):
        response=conn.return_value.getresponse.return_value
        response.status=200
        response.read.side_effect=[b'{"models":[{"name":"demo","size":1}]}',
                                   b'{"capabilities":["completion"],"remote_host":"example.invalid"}']
        self.assertIn('Calculated',checks.ollama(None))
        self.assertEqual(conn.call_count,2)
        self.assertNotIn('RETAILIQ_MODEL',os.environ)

    @patch('retail.brief.HTTPConnection')
    def test_draft_timeout(self,conn):
        os.environ['RETAILIQ_MODEL']='llama3:8b'
        conn.return_value.request.side_effect=TimeoutError
        self.assertIn('verified facts',json.loads(draft({},'verified facts').content)['text'])

    @patch('retail.brief.HTTPConnection')
    def test_generated_draft_label(self,conn):
        os.environ['RETAILIQ_MODEL']='llama3:8b'
        reply=conn.return_value.getresponse.return_value
        reply.status=200
        reply.read.return_value=b'{"response":"Check dates"}'
        text=json.loads(draft({'orders':1},'backup').content)['text']
        self.assertIn('Check dates',text)
        self.assertIn('verify before use',text)

    @patch('local_checks.shutil.which',return_value='docker')
    @patch('local_checks.invoke')
    def test_desktop_context(self,invoke,_):
        pipe='npipe:////./pipe/dockerDesktopLinuxEngine'
        invoke.side_effect=[pipe,'29.9.3','','']
        self.assertIn('skipped',checks.docker(None))
        self.assertIn(pipe,invoke.call_args.args[0])

    @patch('local_checks.invoke',return_value='ssh://example.invalid')
    def test_no_remote(self,invoke):
        with self.assertRaises(ValueError):
            checks.local_docker(None)
        invoke.assert_called_once()

    @patch('local_checks.shutil.which',return_value='docker')
    @patch('local_checks.invoke')
    def test_failure_shows_stage_without_stderr(self,invoke,_):
        invoke.side_effect=['unix:///var/run/docker.sock','29',subprocess.CalledProcessError(1,'docker',stderr='private')]
        result=checks.docker(None)
        self.assertIn('Compose configuration',result)
        self.assertNotIn('private',result)

    def test_windows_csv_and_changed_values(self):
        from pathlib import Path
        from django.conf import settings
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            shutil.copytree(settings.BASE_DIR/'PowerBI',root/'PowerBI',ignore=shutil.ignore_patterns('*.pbix','.pbi'))
            csv=root/'PowerBI/Olist.csv'
            csv.write_bytes(b'\r\n'.join(csv.read_bytes().splitlines())+b'\r\n')
            self.assertIn('13 embedded tables',checks.bi(root))
            csv.write_bytes(csv.read_bytes()+b'changed')
            with self.assertRaises(ValueError):
                checks.bi(root)
