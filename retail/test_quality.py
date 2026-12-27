from .quality import *
from .services import ingest, publish
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import load_workbook


class Quality(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create(username="staff", is_staff=True)
        cls.c = Client.objects.create(
            name="Orchard", login=User.objects.create(username="cust")
        )
        df = control("Orchard", False)
        cls.fix = df.iloc[4500:].to_csv().encode()
        ingest(cls.c, cls.a, df.iloc[:4500].to_csv().encode())
        publish(cls.c, cls.a)

    def setUp(self):
        self.client.force_login(self.a)

    def test_gap(self):
        s = audit(self.c)[0]
        self.assertEqual(
            (s["missing"], s["variance"], s["completeness"]), (500, -75000, 90)
        )
        self.client.post("/quality/")
        self.client.post("/quality/")
        self.assertEqual(Case.objects.count(), 1)

    def test_recovery(self):
        self.client.post(
            "/quality/",
            {"action": "import", "file": SimpleUploadedFile("march.csv", self.fix)},
        )
        self.assertEqual(QualityRun.objects.get().result["missing"], 0)
        self.assertFalse(audit(self.c)[0]["report_current"])
        publish(self.c, self.a)
        self.assertTrue(audit(self.c)[0]["report_current"])

    def test_mismatch(self):
        Sale.objects.filter(client=self.c, ref="T1").update(units=300)
        self.assertEqual(audit(self.c)[0]["mismatched"], 1)

    def test_export(self):
        r = self.client.get("/quality/?xlsx=1")
        self.assertEqual(
            load_workbook(io.BytesIO(r.content))["Exceptions"].max_row, 501
        )

    def test_customer(self):
        self.client.force_login(self.c.login)
        self.assertEqual(self.client.get("/quality/").status_code, 302)

    def test_anomaly(self):
        Sale.objects.filter(client=self.c, ref="T20").update(rupees=999999)
        self.assertIn("2026-01-21", [a["day"] for a in audit(self.c)[3]])
