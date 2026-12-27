from django.test import TestCase
from django.contrib.auth.models import User
from .real import SOURCES
from .models import Client,ResearchRun
from openpyxl import load_workbook
from io import BytesIO

class Edge(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create(username='staff',is_staff=True))
        self.buyer=User.objects.create(username='consumer')
        Client.objects.create(login=self.buyer,name='Orchard')
    def test_switch(self):
        for k,(label,*_) in SOURCES.items():
            r=self.client.get('/lab/?source='+k)
            self.assertContains(r,label)
            self.assertEqual(r.context['dataset'],k)
            self.assertEqual(self.client.get('/history/').context['s']['key'],k)
            self.assertEqual(self.client.get('/datasets/').context['d']['key'],k)
            self.assertContains(self.client.get('/lab/?export=csv'),label)
            book=load_workbook(BytesIO(self.client.get('/lab/?export=xlsx').content))
            self.assertEqual(book.active['B1'].value,label)
    def test_scoping(self):
        self.client.get('/datasets/?source=journey')
        self.assertContains(self.client.get('/lab/'),'Brand-type preference')
        self.client.get('/history/?source=walmart')
        self.assertContains(self.client.get('/lab/?q=Store+20'),'Store 20 · USD')
        self.client.post('/history/?source=walmart',{'action':'Case','subject':'Check stores'})
        self.assertEqual(self.client.get('/lab/?source=instacart').context['records'],0)
        self.assertEqual(self.client.get('/lab/?source=walmart').context['records'],1)
        self.assertEqual(self.client.get('/lab/?source=invalid').status_code,404)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get('/lab/?source=uci&export=xlsx').status_code,302)
    def test_evidence(self):
        s=self.client.get('/lab/?source=instacart').context['s']
        self.assertTrue(all(r[4]>1 and r[2]>=500 for r in s['blocks'][0]['rows']))
        self.assertTrue(self.client.get('/lab/?q=with+banana').context['answer'].startswith('Banana →'))
        self.assertEqual(sum(r[1] for r in self.client.get('/lab/?source=journey').context['s']['blocks'][0]['rows']),2500)
        self.assertEqual(sum(r[1] for r in self.client.get('/lab/?source=walmart').context['s']['blocks'][0]['rows']),143)
