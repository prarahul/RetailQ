from django.test import TestCase
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib.auth.models import User
from . import models as db
from .services import ingest
from io import StringIO


class PhaseOne(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create(username="staff", is_staff=True)
        cls.c = db.Client.objects.create(
            name="Original", login=User.objects.create(username="original")
        )
        ingest(
            cls.c,
            cls.staff,
            b"ref,date,store,sku,units,rupees\nX,2026-01-01,1,1,1,45\n",
        )
        call_command("phase1", stdout=StringIO())

    def test_repeat(self):
        call_command("phase1", stdout=StringIO())
        self.assertEqual(db.HistoricalTicket.objects.count(), 2000)
        self.assertEqual(db.Sale.objects.get().rupees, 45)
        self.assertEqual(db.Geography.objects.values("state").distinct().count(), 15)

    def test_staff(self):
        self.client.force_login(self.staff)
        r = self.client.get("/operations/")
        self.assertContains(r, "CSAT")
        self.assertEqual(len(r.context["scores"]), 3)
        self.assertEqual(r.context["sections"][0][1], [("North", "45")])

    def test_customer(self):
        self.client.force_login(self.c.login)
        self.assertEqual(self.client.get("/operations/").status_code, 302)

    def test_incomplete(self):
        db.CustomerFeedback.objects.first().delete()
        with self.assertRaises(CommandError):
            call_command("phase1", stdout=StringIO())
