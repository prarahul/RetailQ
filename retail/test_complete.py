from django.test import TestCase
from django.contrib.auth.models import User
from .models import Client,Milestone,Survey,Department,Employee,CustomerContract
from .services import ticket
from datetime import date

class OperationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff=User.objects.create(username='agent',is_staff=True)
        cls.customer=User.objects.create(username='buyer')
        cls.c=Client.objects.create(name='Orchard',login=cls.customer)
        cls.other=Client.objects.create(name='Harbour',login=User.objects.create(username='second'))
        cls.url=f'/api/{cls.c.pk}/'
        cls.t=ticket(cls.c,cls.customer,'Investigate missing sales','P1')

    def setUp(self):
        self.client.force_login(self.staff)

    def send(self,action,status=200,**kw):
        body={'action':action,'case':self.t.pk,**kw}
        r=self.client.post(self.url,body)
        self.assertEqual(r.status_code,status,r.content[:100])
        return r.json()

    def test_private(self):
        self.send('route',owner='Analyst 01',topic='Data',department='BI',cause='secret RCA',correction='replace feed',prevention='add control')
        self.send('internal',body='Private note here')
        self.send('guide',title='Internal guide',procedure='Private solution')
        d=self.send('Investigating')
        self.assertEqual(d['cases'][0]['owner'],'Analyst 01')
        self.assertEqual(d['routes'][0]['prevention'],'add control')
        self.assertEqual(len(d['notes']),2)
        self.client.force_login(self.customer)
        j=self.client.get(self.url)
        for text in ['Private note here','secret RCA','Private solution','replace feed','add control']:
            self.assertNotContains(j,text)
        for action in ['route','internal','guide','goal','profile','progress']:
            self.send(action,403)

    def test_survey(self):
        self.client.force_login(self.customer)
        self.send('survey',400,score=5)
        self.client.force_login(self.staff)
        self.send('Investigating')
        self.send('Resolved',note='Verified totals')
        self.send('survey',403,score=4)
        self.client.force_login(self.customer)
        self.send('survey',400,score=6)
        self.send('survey',score=4,feedback='Useful')
        self.send('survey',400,score=1)
        self.assertEqual(Survey.objects.count(),1)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).json()['surveys'][0]['score'],4)

    def test_account(self):
        team=Department.objects.create(name='Support')
        manager=Employee.objects.create(name='Owner',department=team)
        CustomerContract.objects.create(client=self.c,manager=manager,start=date(2026,1,1),end=date(2027,1,1))
        data=self.send('profile',manager=manager.pk,contact='Account A',region='North',channel='Portal',requirements='Daily')
        self.assertEqual(data['profile']['requirements'],'Daily')
        d=self.send('goal',goal='Improve quality',owner='QA',due='2027-03-01')
        pk=d['goals'][0]['id']
        self.send('progress',400,item=pk,progress=101)
        self.send('progress',item=pk,progress=100)
        self.assertEqual(Milestone.objects.get().progress,100)

    def test_cross_account(self):
        t=ticket(self.other,self.staff,'Other','P3')
        self.send('internal',404,case=t.pk,body='wrong account')
        self.send('route',400,department='bad',topic='Data',owner='Demo')
