from django.test import TestCase
from django.contrib.auth.models import User
from .models import ResearchRun,Sale
from .history import stats
from io import BytesIO
from openpyxl import load_workbook
from pptx import Presentation

class ResearchTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create(username='staff',is_staff=True))

    def test_coverage(self):
        for k,total,count in [('olist',1600887212,99441),('walmart',673721898711,421570),('journey',805746308,2595732),('uci',1944592669,1067366),('instacart',33819106,19955360)]:
            s,_,df,*_=stats(k,{})
            self.assertEqual(int(df[4].sum()),total)
            self.assertEqual(int(df[5].sum()),count)
            self.assertEqual(sum(x[-1] for x in s['trend']),total)
            self.assertContains(self.client.get('/history/?source='+k),s['title'])
    def test_exports(self):
        url='/history/?source=olist&f1=SP&start=2017-01&end=2017-04'
        self.assertContains(self.client.get(url+'&export=csv'),'2017-01,SP')
        self.assertEqual(self.client.post(url,{'action':'Report'}).status_code,302)
        run=ResearchRun.objects.get()
        download='/history/?saved='+str(run.pk)+'&export='
        self.assertEqual(len(Presentation(BytesIO(self.client.get(download+'pptx').content)).slides),3)
        self.assertEqual(load_workbook(BytesIO(self.client.get(download+'xlsx').content)).active['B4'].value,'State = SP')
        self.assertTrue(self.client.get(download+'pdf').content.startswith(b'%PDF'))
    def test_case(self):
        self.client.post('/history/',{'action':'Case','subject':'Investigate delivery lag'})
        r=ResearchRun.objects.get()
        self.client.post('/history/',{'action':'update','run':r.pk,'state':'Resolved','note':'Checked delivery dates'})
        r.refresh_from_db()
        self.assertEqual(r.status,'Resolved')
        self.assertEqual(Sale.objects.count(),0)
    def test_staff_only(self):
        self.client.force_login(User.objects.create(username='customer'))
        self.assertEqual(self.client.get('/history/?export=csv').status_code,302)
