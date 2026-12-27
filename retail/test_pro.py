import os,json
from unittest.mock import patch
from datetime import timedelta
from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone
from .models import Client,Case,Dispatch,Snapshot,Receipt,Guide
from .delivery import scan,emit
from .real import ROOT
from .pro import ask

class Pro(TestCase):
    def setUp(self):
        self.user=User.objects.create(username='viewer')
        self.staff=User.objects.create(username='analyst',is_staff=True)
        self.c=Client.objects.create(name='Test',login=self.user)
        self.case=Case.objects.create(client=self.c,title='duplicate ID',due=timezone.now()+timedelta(minutes=10),priority='P2')
        self.snap=Snapshot.objects.create(client=self.c,data={'months':[]})
        self.client.force_login(self.user)

    def test_scope(self):
        self.assertEqual(self.client.get('/lab/').status_code,302)
        self.assertEqual(self.client.get('/portal/?client=9876').status_code,404)
        self.assertNotContains(self.client.get('/portal/'),'Dispatch log')
        self.client.get(f'/api/{self.c.pk}/{self.snap.pk}.pdf')
        self.assertTrue(Receipt.objects.filter(snapshot=self.snap).exists())

    @patch.dict(os.environ,RETAILIQ_SEND='NO')
    def test_deadline(self):
        scan();scan()
        self.assertEqual(Dispatch.objects.count(),1)
        self.case.due=timezone.now()-timedelta(minutes=1);self.case.save()
        scan();scan()
        self.assertEqual(Dispatch.objects.count(),2)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get('/portal/'),'Preview EML')
        self.assertEqual(self.client.get('/portal/?mail='+str(Dispatch.objects.first().pk)).status_code,200)

    @override_settings(EMAIL_HOST='localhost',DEFAULT_FROM_EMAIL='demo@example.com',EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_mail(self):
        with patch.dict(os.environ,{'RETAILIQ_SEND':'YES',f'REPORT_TO_{self.c.pk}':'test@example.com'}):
            for i in range(2):emit(self.c,'sample','Test','Report',self.snap)
        self.assertEqual(len(mail.outbox),1)
        self.assertTrue(mail.outbox[0].attachments[0][1].startswith(b'%PDF'))

    def test_study(self):
        study=json.loads((ROOT/'study.json').read_text())
        self.assertEqual(sum(x[1] for x in study['sentiment']),study['n'])
        self.assertIn('29',ask('late deliveries in ES category "bed bath table" first observed',study))
        self.client.force_login(self.staff)
        self.assertContains(self.client.get('/lab/?q=sentiment'),'40950')

    @patch.dict(os.environ,RETAILIQ_MODEL='')
    def test_solution(self):
        Guide.objects.create(client=self.c,title='Duplicate handling',procedure='Review duplicate keys',author='test')
        self.client.force_login(self.staff)
        self.assertContains(self.client.post(f'/brief/ticket/{self.case.pk}/'),'Review duplicate keys')

    @patch.dict(os.environ,RETAILIQ_SEND='NO')
    def test_scheduled_pdf(self):
        from .automation import run_plan,PublicationPlan
        from .services import ingest
        from .quality import control
        from datetime import time
        self.c.name='Orchard'
        self.c.save()
        self.snap.delete()
        plan=PublicationPlan.objects.create(client=self.c,enabled=True,at=time(0,0))
        ingest(self.c,self.staff,control('Orchard',False).to_csv().encode())
        with self.captureOnCommitCallbacks(execute=True):
            run_plan(plan.pk)
            run_plan(plan.pk)
        d=Dispatch.objects.get()
        self.assertEqual(d.snapshot_id,Snapshot.objects.get().pk)
        self.assertEqual(d.status,'Preview')
