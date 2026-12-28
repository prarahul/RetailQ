import os
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command, CommandError
from django.test import TestCase, SimpleTestCase, override_settings
from config.public import database
from start_connected import environment, smtp_auth
from .delivery import emit
from .mailing import email_enabled, set_email_enabled
from .models import Client, Dispatch, EmailControl, Snapshot

class ConnectionTests(SimpleTestCase):
    def test_isolated_environment(self):
        with patch.dict(os.environ, {'RETAILIQ_LOCAL':'1','PGHOST':'elsewhere','DATABASE_URL':'other',
          'SMTP_PASSWORD':'old','SLA_TO':'other@example.test','RETAILIQ_PUBLIC':'1'}, clear=False):
            env=environment('me@gmail.com','x'*16,False,'secret')
        self.assertEqual(env['RETAILIQ_DISPATCH_MODE'],'preview')
        self.assertEqual(env['SMTP_PASSWORD'],'x'*16)
        self.assertEqual(env['RETAILIQ_SEND'],'NO')
        for key in ('RETAILIQ_LOCAL','PGHOST','DATABASE_URL','RETAILIQ_PUBLIC','SLA_TO'):
            self.assertNotIn(key,env)

    @patch('start_connected.smtplib.SMTP')
    def test_tls_auth_does_not_send(self, smtp):
        conn=smtp.return_value.__enter__.return_value
        smtp_auth('me@gmail.com','x'*16)
        smtp.assert_called_once_with('smtp.gmail.com',587,timeout=20)
        conn.starttls.assert_called_once()
        conn.login.assert_called_once_with('me@gmail.com','x'*16)
        conn.send_message.assert_not_called()
        conn.sendmail.assert_not_called()

    def test_public_database_url(self):
        config=database('postgresql://a%40b:pw%40ss@db.example.test/demo?sslmode=disable&channel_binding=require')
        self.assertEqual(config['USER'],'a@b')
        self.assertEqual(config['PASSWORD'],'pw@ss')
        self.assertEqual(config['OPTIONS']['sslmode'],'require')
        self.assertEqual(config['OPTIONS']['channel_binding'],'require')
        with self.assertRaises(ValueError):
            database('http://wrong')

@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
                   EMAIL_HOST='smtp.gmail.com',EMAIL_HOST_USER='me@gmail.com',
                   EMAIL_HOST_PASSWORD='test-password', DEFAULT_FROM_EMAIL='me@gmail.com')
@patch.dict(os.environ,{'RETAILIQ_SEND':'YES','RETAILIQ_PUBLIC':'0','RETAILIQ_LOCAL':'0','RETAILIQ_EMAIL_LOCK':'0'},clear=False)
class ConnectedDispatchTests(TestCase):
    def setUp(self):
        self.staff=User.objects.create_user('analyst',is_staff=True)
        self.client_record=Client.objects.create(name='Demo',login=User.objects.create_user('buyer'))
        self.snapshot=Snapshot.objects.create(client=self.client_record,data={'months':[]})
        self.client.force_login(self.staff)

    @patch.dict(os.environ,{'RETAILIQ_DISPATCH_MODE':'preview'})
    def test_preview_automation_does_not_send_but_manual_can(self):
        emit(self.client_record,'report-1','Example','Test',self.snapshot)
        self.assertEqual(Dispatch.objects.get().status,'Preview')
        self.assertEqual(len(mail.outbox),0)
        data=dict(client=str(self.client_record.pk),action='send',confirm='yes',subject='Self check',
                  body='Test',to='me@gmail.com',snapshot=str(self.snapshot.pk),formats=['pdf'])
        self.assertRedirects(self.client.post('/email/',data),'/email/')
        self.assertEqual(len(mail.outbox),1)

    @patch.dict(os.environ,{'RETAILIQ_DISPATCH_MODE':'self'})
    def test_self_mode_ignores_other_recipient(self):
        with patch.dict(os.environ,{f'REPORT_TO_{self.client_record.pk}':'other@example.test'}):
            for _ in range(2):
                emit(self.client_record,'report-1','Example','Test',self.snapshot)
        self.assertEqual(len(mail.outbox),1)
        self.assertEqual(mail.outbox[0].to,['me@gmail.com'])
        self.assertEqual(Dispatch.objects.get().recipient,'me@gmail.com')

    @patch.dict(os.environ,{'RETAILIQ_PUBLIC':'1','RETAILIQ_DISPATCH_MODE':'normal'})
    def test_public_lock_overrides_persisted_enabled_control(self):
        EmailControl.objects.create(pk=1,enabled=True)
        self.assertFalse(email_enabled())
        with self.assertRaises(ValueError):
            set_email_enabled(True)
        self.assertContains(self.client.get('/email/'),'External email is locked')
        emit(self.client_record,'report-2','Example','Test',self.snapshot)
        self.assertEqual(len(mail.outbox),0)

    def test_health_endpoint(self):
        self.assertEqual(self.client.get('/healthz/').json(),{'status':'ok'})

class BootstrapTests(TestCase):
    @patch.dict(os.environ,{'RETAILIQ_PUBLIC':'0'})
    def test_bootstrap_refuses_local_database(self):
        with self.assertRaises(CommandError):
            call_command('bootstrap_public')

    @patch.dict(os.environ,{'RETAILIQ_PUBLIC':'1','RETAILIQ_DISPATCH_MODE':'preview','PUBLIC_ANALYST_PASSWORD':'a-unique-long-strong-Pass-87!'})
    def test_fresh_demo_and_repeat(self):
        from io import StringIO
        from tempfile import TemporaryDirectory
        from pathlib import Path
        cwd=Path.cwd()
        with TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                call_command('bootstrap_public',stdout=StringIO())
                staff=User.objects.get(username='analyst')
                self.assertTrue(staff.check_password(os.environ['PUBLIC_ANALYST_PASSWORD']))
                self.assertEqual(Client.objects.count(),2)
                self.assertTrue(all(not c.login.has_usable_password() for c in Client.objects.select_related('login')))
                call_command('bootstrap_public',stdout=StringIO())
                self.assertEqual(Client.objects.count(),2)
            finally:
                os.chdir(cwd)
