from django.test import TestCase
from django.contrib.auth.models import User
from .real import SOURCES
from .models import Client
from .services import Sale

class Datasets(TestCase):
    def setUp(self):
        self.person=User.objects.create(username='buyer')
        self.staff=User.objects.create(username='agent',is_staff=True)
        Client.objects.create(name='Orchard',login=self.person)
    def test_staff(self):
        self.client.force_login(self.staff)
        for k in SOURCES:
            url='/datasets/?source='+k
            r=self.client.get(url)
            self.assertContains(r,SOURCES[k][0])
            self.assertTrue(r.context['d']['trend'])
            self.assertTrue(r.context['d']['rank'])
            self.assertContains(self.client.get(url+'&export=1'),'Source URL')
        self.assertEqual(Sale.objects.count(),0)
        self.assertEqual(self.client.get('/datasets/?source=bad').status_code,404)
    def test_restricted(self):
        self.client.force_login(self.person)
        self.assertEqual(self.client.get('/datasets/?export=1').status_code,302)
