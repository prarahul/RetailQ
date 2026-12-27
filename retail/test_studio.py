from django.test import TestCase
from django.contrib.auth.models import User
from .models import Case,Client
from django.utils.timezone import now
from unittest.mock import patch
import os

class StudioTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create(username='staff',is_staff=True))
        self.url='/history/?source=olist&f1=ES&f2=bed+bath+table&f3=First+observed+order'
    @patch.dict(os.environ,RETAILIQ_MODEL='')
    def test_segment(self):
        response=self.client.get(self.url)
        self.assertContains(response,'-9.07 pp')
        self.assertContains(response,'68.65%')
        self.assertIn('154 of 183',self.client.post(self.url,{'action':'brief'}).json()['text'])
    @patch.dict(os.environ,RETAILIQ_MODEL='test')
    def test_ticket(self):
        c=Case.objects.create(client=Client.objects.create(name='demo',login=User.objects.create(username='buyer')),title='Check March',priority='P2',due=now())
        url=f'/brief/ticket/{c.pk}/'
        with patch('retail.brief.HTTPConnection') as conn:
            r=conn.return_value.getresponse.return_value
            r.status=200
            r.read.return_value=b'{"response":"sample draft"}'
            self.assertIn('sample draft',self.client.post(url).json()['text'])
            conn.return_value.request.side_effect=OSError()
            self.assertIn('Check March',self.client.post(url).json()['text'])
        self.client.force_login(c.client.login)
        self.assertEqual(self.client.post(url).status_code,302)
