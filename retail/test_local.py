from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import os
from local_checks import inbox,bi,ollama
from .models import Client,Snapshot
from .delivery import emit
from django.conf import settings

class Offline(TestCase):
    def test_model(self):
        with patch.dict(os.environ),patch('local_checks.HTTPConnection') as connect:
            connect.return_value.getresponse.return_value.status=200
            connect.return_value.getresponse.return_value.read.side_effect=[
                b'{"models":[{"name":"remote-cloud","size":1},{"name":"demo","size":2}]}',
                b'{"capabilities":["completion"]}',b'{"response":"ready"}']
            self.assertIn('verified',ollama(None))
            self.assertEqual(os.environ['RETAILIQ_MODEL'],'demo')

    def test_project(self):
        self.assertIn('13 embedded tables',bi(settings.BASE_DIR))

    def test_mail(self):
        with TemporaryDirectory() as folder,override_settings(BASE_DIR=Path(folder)),patch.dict(os.environ,RETAILIQ_LOCAL='1',RETAILIQ_SEND='YES'):
            self.assertIn('verified',inbox(Path(folder)))
            u=User.objects.create(username='buyer')
            c=Client.objects.create(login=u,name='Shop')
            s=Snapshot.objects.create(client=c,data={'months':[]})
            with patch('django.core.mail.EmailMessage.send') as live:
                d=emit(c,'s1','Example','Local test',s)
                live.assert_not_called()
            d.refresh_from_db()
            self.assertEqual(d.status,'Local inbox')
            self.assertIn(b'application/pdf',(Path(folder)/'LocalInbox'/f'dispatch-{d.pk}.eml').read_bytes())
            self.client.force_login(u)
            self.assertEqual(self.client.get('/integrations/').status_code,302)
            self.client.force_login(User.objects.create(username='analyst',is_staff=True))
            self.assertContains(self.client.get('/integrations/'),'Offline setup')
