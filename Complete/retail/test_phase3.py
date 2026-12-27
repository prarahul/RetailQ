from datetime import time
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Client, PublicationPlan, Snapshot, Receipt
from .services import ingest, publish
from .quality import control
from .automation import run_plan


class Workspace(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create(username="staff", is_staff=True)
        cls.c = Client.objects.create(name="Orchard",login=User.objects.create(username="orchard"))
        cls.url = f"/api/{cls.c.pk}/"
        cls.csv = control("Orchard",False).to_csv().encode()

    def setUp(self):
        self.client.force_login(self.u)

    def test_held(self):
        ingest(self.c,self.u,b"ref,date,store,sku,units,rupees\nT0,2026-01-01,1,1,1,45\n")
        plan=PublicationPlan.objects.create(client=self.c,at=time.min,enabled=True)
        run_plan(plan.pk)
        plan.refresh_from_db()
        self.assertIn("Held",plan.result)
        self.assertFalse(Snapshot.objects.exists())

    def test_once(self):
        ingest(self.c,self.u,self.csv)
        self.client.post(self.url,dict(action="schedule",at="00:00",enabled="on"))
        plan=PublicationPlan.objects.get()
        run_plan(plan.pk)
        run_plan(plan.pk)
        self.assertEqual(Snapshot.objects.count(),1)
        plan.last_day=None
        plan.save()
        run_plan(plan.pk)
        self.assertEqual(Snapshot.objects.count(),1)
        plan.refresh_from_db()
        self.assertEqual(plan.result,"Already current")

    def test_portal(self):
        ingest(self.c,self.u,self.csv)
        r=publish(self.c,self.u)
        url=self.url+str(r.pk)+".csv"
        self.client.get(url)
        self.assertFalse(Receipt.objects.exists())
        self.client.force_login(self.c.login)
        self.assertEqual(self.client.post(self.url,dict(action="schedule",at="09:00")).status_code,403)
        self.assertEqual(self.client.get(self.url+"?analytics=1").json()["insights"],[])
        for _ in range(2):
            self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(Receipt.objects.count(),1)

    def test_sales(self):
        ingest(self.c,self.u,self.csv)
        data=self.client.get(self.url+"?analytics=1").json()
        self.assertEqual(sum(x["revenue"] for x in data["insights"]),750000)
        self.assertEqual(sum(x["orders"] for x in data["insights"]),5000)

    def test_navigation(self):
        ingest(self.c,self.u,self.csv)
        page=self.client.get("/quality/")
        self.assertContains(page,f'/?client={self.c.pk}&page=Reports')
        self.assertContains(page,"Open reports")
        self.assertContains(self.client.get("/"),"Quality audit")

    def test_password(self):
        self.u.set_password("old-demo-test")
        self.u.save()
        self.client.force_login(self.u)
        self.assertContains(self.client.get("/password/"),"Change password")
        new="random-test-only!9342"
        response=self.client.post("/password/",dict(old_password="old-demo-test",new_password1=new,new_password2=new))
        self.assertEqual(response.status_code,302)
        self.assertTrue(self.client.get("/session/").json()["staff"])
