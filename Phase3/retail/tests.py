from django.test import TestCase
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from .services import *
from .reports import render_file
from openpyxl import load_workbook
from pptx import Presentation


class Workflow(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create(username="admin", is_staff=True)
        cls.c = Client.objects.create(name="A", login=User.objects.create(username="a"))
        cls.b = Client.objects.create(name="B", login=User.objects.create(username="b"))
        cls.raw = (header + "\nA,2026-01-01,1,1,2,90\n").encode()

    def setUp(self):
        self.url = f"/api/{self.c.id}/"

    def test_anonymous(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_customer(self):
        self.client.force_login(self.b.login)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        r = publish(self.c, self.a)
        self.assertEqual(self.client.get(self.url + f"{r.id}.pdf").status_code, 404)

    def test_upload(self):
        self.client.force_login(self.a)
        for code in (200, 400):
            r = self.client.post(
                self.url,
                dict(action="upload", file=SimpleUploadedFile("a.csv", self.raw)),
            )
            self.assertEqual(r.status_code, code)
        self.assertEqual(Sale.objects.count(), 1)

    def test_quarantine(self):
        b = ingest(
            self.c,
            self.a,
            self.raw + b"A,2026-01-01,1,1,2,90\nB,2026-01-01,1,1,2,0\ninvalid\n",
        )
        self.assertEqual((b.accepted, b.rejected, Case.objects.count()), (1, 3, 1))

    def test_versions(self):
        r = publish(self.c, self.a)
        ingest(self.c, self.a, self.raw)
        self.client.force_login(self.c.login)
        self.assertEqual(
            self.client.post(self.url, {"action": "publish"}).status_code, 403
        )
        self.assertFalse(self.client.get(self.url).json()["data"]["months"])
        publish(self.c, self.a)
        self.assertEqual(
            self.client.get(self.url).json()["data"]["months"][0]["revenue"], 90
        )

    def test_formats(self):
        ingest(self.c, self.a, self.raw)
        r = publish(self.c, self.a)

        def file(fmt):
            return io.BytesIO(render_file(r, fmt).content)

        self.assertEqual(load_workbook(file("xlsx"))["Months"]["B2"].value, 90)
        self.assertIn(b"90", file("csv").read())
        self.assertTrue(file("pdf").read().startswith(b"%PDF"))
        self.assertEqual(len(Presentation(file("pptx")).slides), 1)

    def test_case(self):
        t = ticket(self.c, self.c.login, "Check", "P2")
        for u, a, code in [
            (self.c.login, "Resolved", 403),
            (self.a, "Investigating", 200),
            (self.a, "Resolved", 200),
            (self.c.login, "Closed", 200),
        ]:
            self.client.force_login(u)
            self.assertEqual(
                self.client.post(
                    self.url, dict(action=a, case=t.id, note="checked")
                ).status_code,
                code,
            )
        t.refresh_from_db()
        self.assertEqual(t.status, "Closed")

    def test_changes(self):
        from .models import Change

        self.client.force_login(self.c.login)
        self.client.post(self.url, dict(action="Request change", note="Reissue report"))
        x = Change.objects.get()
        for actor, a, code in [
            (self.c.login, "Approved", 403),
            (self.a, "Implemented", 400),
            (self.a, "Approved", 200),
            (self.a, "Implemented", 200),
        ]:
            self.client.force_login(actor)
            self.assertEqual(
                self.client.post(
                    self.url, dict(action=a, case=x.id, note="Checked")
                ).status_code,
                code,
            )
        x.refresh_from_db()
        self.assertEqual(x.snapshot.client, self.c)

    def test_overdue(self):
        from config.worker import escalate

        t = ticket(self.c, "admin", "Due", "P1")
        t.due = now() - timedelta(hours=1)
        t.save()
        escalate.run()
        escalate.run()
        self.assertEqual(Event.objects.filter(case=t).count(), 2)
