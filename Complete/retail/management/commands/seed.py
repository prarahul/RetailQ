from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.models import User
from retail.services import *
from pathlib import Path
import os


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--scale", action="store_true")

    @transaction.atomic
    def handle(self, *args, **opts):
        if Client.objects.exists():
            return
        password = os.environ["DEMO_PASSWORD"]
        User.objects.create_superuser("analyst", "", password)
        folder = Path("samples")
        folder.mkdir(exist_ok=True)
        for j, name in enumerate(
            ["Orchard", "Harbour", "Cedar", "Willow", "Summit"][
                : 5 if opts["scale"] else 2
            ]
        ):
            c = Client.objects.create(
                name=name,
                login=User.objects.create_user(name.lower(), password=password),
            )
            fix = []
            rows = []

            def encode(items):
                return (header + "\n" + "\n".join(items) + "\n").encode()

            for i in range(200000 if opts["scale"] else 5000):
                k = i % (500 if opts["scale"] else 10)
                d = (
                    date(2024, 1, 1) + timedelta(days=(i * 37) % 1095)
                    if opts["scale"]
                    else date(2026, 1 if i < 1000 else 2 if i < 3000 else 3, i % 28 + 1)
                )
                s = (i * 73 % 1000 if opts["scale"] else (i // 10) % 10) + 1
                q = 1 + j + (i // 500 % 6 if opts["scale"] else 0)
                row = f"T{i},{d},{s},{k+1},{q},{q*prices[k%10]}"
                (fix if not opts["scale"] and not j and i >= 4500 else rows).append(row)
                if len(rows) == 25000:
                    ingest(c, "seed", encode(rows))
                    rows = []
            if rows:
                ingest(c, "seed", encode(rows))
            publish(c, "seed")
            if fix:
                (folder / "march.csv").write_bytes(encode(fix))
                (folder / "errors.csv").write_bytes(
                    encode([rows[0], "X,2026-03-12,1,2,1,5", "Y,2026-03-13,1,501,1,60"])
                )
                ticket(
                    c,
                    c.login,
                    "March revenue fell 25%. Can you verify the store feed?",
                    "P2",
                )
