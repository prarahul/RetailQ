from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from retail import models as db
from retail.services import prices

regions = {
    "North": {
        "Punjab": "Sangrur Ludhiana Amritsar Patiala Jalandhar Bathinda Mohali",
        "Haryana": "Ambala Gurugram Faridabad Hisar Panipat Karnal",
        "Rajasthan": "Jaipur Udaipur Jodhpur Kota Ajmer Bikaner Alwar",
        "Uttar Pradesh": "Lucknow Meerut Agra Kanpur Noida Varanasi Prayagraj Gorakhpur",
    },
    "West": {
        "Maharashtra": "Pune Mumbai Nagpur Nashik Thane Kolhapur Solapur Satara",
        "Gujarat": "Ahmedabad Surat Rajkot Vadodara Bhavnagar Jamnagar Gandhinagar",
        "Goa": "Panaji Margao Mapusa",
    },
    "South": {
        "Karnataka": "Bengaluru Mysuru Mangaluru Hubballi Belagavi Udupi Ballari",
        "Telangana": "Hyderabad Warangal Karimnagar Nizamabad Khammam",
        "Kerala": "Kochi Kozhikode Thrissur Kollam Kannur Thiruvananthapuram",
        "Tamil Nadu": "Chennai Madurai Coimbatore Salem Tiruppur Erode Vellore",
    },
    "East": {
        "West Bengal": "Kolkata Howrah Durgapur Siliguri Asansol Malda",
        "Bihar": "Patna Gaya Bhagalpur Muzaffarpur Darbhanga Purnia",
        "Odisha": "Bhubaneswar Cuttack Puri Rourkela Sambalpur Berhampur",
    },
    "Central": {
        "Madhya Pradesh": "Bhopal Indore Gwalior Jabalpur Ujjain Rewa Satna Sagar Ratlam Dewas Chhindwara"
    },
}
teams = ["Support", "Quality", "Engineering", "BI", "Operations"]
topics = [
    "Customer query",
    "Amount mismatch",
    "Missing feed",
    "Report revision",
    "Delayed delivery",
]
categories = "Drinks Dairy Staples Snacks Cleaning Hygiene Laundry Cosmetics Bakery Sauces Tea Coffee Oils Cereals Confectionery".split()


def named(model, values):
    return model.objects.bulk_create([model(name=v) for v in values])


def catalog():
    cities = []
    for market, states in regions.items():
        area = db.Market.objects.create(name=market)
        for state, names in states.items():
            cities.extend(
                db.Geography(name=name, state=state, market=area)
                for name in names.split()
            )
    db.Geography.objects.bulk_create(cities)
    brands = named(db.Brand, [f"Brand {i+1:02}" for i in range(50)])
    cats = named(db.Category, categories)
    db.Product.objects.bulk_create(
        [
            db.Product(
                sku=i + 1,
                name=f"{cats[i%15]} {i+1}",
                brand=brands[i % 50],
                category=cats[i % 15],
                price=prices[i % 10],
            )
            for i in range(500)
        ]
    )
    db.Store.objects.bulk_create(
        [
            db.Store(code=i + 1, name=f"Outlet {i+1}", geography=cities[i % 100])
            for i in range(1000)
        ]
    )
    depts = named(db.Department, teams)
    for d, step in zip(
        depts,
        [
            "Confirm the market and reporting period.",
            "Reconcile amounts against approved unit prices.",
            "Compare expected and received feed IDs.",
            "Record approval before publishing revisions.",
            "Check the due date and escalate overdue deliveries.",
        ],
    ):
        db.KnowledgeBase.objects.create(
            name=d.name + " procedure", department=d, procedure=step
        )
    return db.Employee.objects.bulk_create(
        [
            db.Employee(name=f"Analyst {i+1:02}", department=depts[i % 5])
            for i in range(30)
        ]
    )


def history(c, j, staff):
    contract = db.CustomerContract.objects.create(
        client=c,
        manager=staff[j % 6 * 5 + 4],
        start=date(2024, 1, 1),
        end=date(2026, 12, 31),
    )
    report = db.Deliverable.objects.create(
        contract=contract, title="Daily retail snapshot"
    )
    schedule = db.DeliverySchedule.objects.create(
        report=report, frequency="Daily", deadline=time(9 + j % 5)
    )
    plan = db.BusinessPlan.objects.create(
        contract=contract, objective="Improve delivery reliability and resolution time"
    )
    for metric, target in [
        ("On-time delivery", 98),
        ("Resolution SLA", 98),
        ("CSAT", 95),
    ]:
        db.BusinessKPI.objects.create(plan=plan, metric=metric, target_pct=target)
    start = datetime(2024, 1, 1, 9 + j % 5, tzinfo=ZoneInfo("Asia/Kolkata"))
    logs = []
    tickets = []
    for i in range(1000):
        due = start + timedelta(days=i)
        logs.append(
            db.DeliveryLog(
                schedule=schedule,
                due=due,
                delivered=(
                    None
                    if (i + j) % 149 == 0
                    else due + timedelta(minutes=40 if (i + j) % 29 == 0 else -15)
                ),
            )
        )
    db.DeliveryLog.objects.bulk_create(logs)
    for i in range(2000):
        team = (
            1 + i // 2 % 2
            if i % 2 == 0
            else (3 if i % 20 == 1 else (0 if i % 4 == 3 else 4))
        )
        opened = start + timedelta(days=i // 2, hours=5 * (i % 2))
        tickets.append(
            db.HistoricalTicket(
                client=c,
                reference=f"P1-{c.pk}-{i:04}",
                analyst=staff[(i // 5 % 6) * 5 + team],
                topic=topics[team],
                opened=opened,
                due=opened + timedelta(hours=c.hours),
                resolved=opened
                + timedelta(hours=30 if (i + j) % 19 == 0 else 1 + i % 12),
            )
        )
    db.HistoricalTicket.objects.bulk_create(tickets)
    db.CustomerFeedback.objects.bulk_create(
        [
            db.CustomerFeedback(ticket=t, rating=2 if (i + j) % 17 == 0 else 4 + i % 2)
            for i, t in enumerate(tickets[::5])
        ]
    )
    db.RootCauseAnalysis.objects.bulk_create(
        [
            db.RootCauseAnalysis(
                ticket=t,
                cause=t.topic,
                corrective_action=(
                    "Reload source"
                    if t.topic == "Missing feed"
                    else "Recalculate amount"
                ),
                prevention="Reconcile counts and totals before release",
            )
            for t in tickets[::2]
        ]
    )
    db.HistoricalChange.objects.bulk_create(
        [
            db.HistoricalChange(
                ticket=t,
                description="Revise monthly snapshot grouping",
                decision="Declined" if i % 11 == 0 else "Approved",
            )
            for i, t in enumerate(tickets[1::20])
        ]
    )


class Command(BaseCommand):
    help = "Load or verify synthetic operations, preserving all existing live data"

    @transaction.atomic
    def handle(self, *args, **opts):
        clients = list(db.Client.objects.order_by("pk"))
        if not clients:
            raise CommandError("Run seed first")
        if not db.Market.objects.exists():
            staff = catalog()
        else:
            staff = list(db.Employee.objects.order_by("pk"))
        for j, c in enumerate(clients):
            if not db.CustomerContract.objects.filter(client=c).exists():
                history(c, j, staff)
        n = len(clients)
        counts = {
            db.Market: 5,
            db.Geography: 100,
            db.Store: 1000,
            db.Product: 500,
            db.Brand: 50,
            db.Category: 15,
            db.Department: 5,
            db.Employee: 30,
            db.KnowledgeBase: 5,
            db.CustomerContract: n,
            db.Deliverable: n,
            db.DeliverySchedule: n,
            db.BusinessPlan: n,
            db.BusinessKPI: n * 3,
            db.HistoricalTicket: n * 2000,
            db.CustomerFeedback: n * 400,
            db.RootCauseAnalysis: n * 1000,
            db.HistoricalChange: n * 100,
            db.DeliveryLog: n * 1000,
        }
        for model, expected in counts.items():
            actual = model.objects.count()
            if actual != expected:
                raise CommandError(
                    f"{model.__name__}: {actual} vs expected {expected}. Rolled back."
                )
            self.stdout.write(f"{model.__name__}: {actual}")
        if (
            db.Sale.objects.exclude(sku__in=db.Product.objects.values("sku")).exists()
            or db.Sale.objects.exclude(
                store__in=db.Store.objects.values("code")
            ).exists()
        ):
            raise CommandError("Unmatched sales key")
        connection.check_constraints()
        self.stdout.write(
            f"Validated {db.Sale.objects.count()} existing sales. Phase 1 OK."
        )
