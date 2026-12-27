import csv, io, hashlib, re
from datetime import date, timedelta
from django.db import transaction
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError
from .models import Batch, Client, Sale, Error, Case, Event, Snapshot

header = "ref,date,store,sku,units,rupees"
prices = [45, 60, 90, 100, 120, 150, 180, 200, 240, 315]


def log(c, user, note, case=None):
    Event.objects.create(client=c, actor=str(user), note=note, case=case)


def ticket(c, user, title, p):
    if p not in ["P1", "P2", "P3", "P4"] or not 1 <= len(title.strip()) <= 180:
        raise ValidationError("Check title and priority")
    t = Case.objects.create(
        client=c,
        title=title,
        priority=p,
        due=now() + timedelta(hours={"P1": 4, "P2": 8, "P3": c.hours, "P4": 48}[p]),
    )
    log(c, user, title, t)
    from .delivery import emit

    transaction.on_commit(
        lambda: emit(
            c,
            f"ticket-{t.pk}",
            f"Ticket received · {c.name} · #{t.pk}",
            f"Hello {c.name} team,\n\nWe have received ticket #{t.pk}: {t.title}. "
            f"Priority: {t.priority}. We will keep you updated.\n\nRetailIQ Support",
        )
    )
    return t


@transaction.atomic
def ingest(c, user, raw):
    Client.objects.select_for_update().get(pk=c.pk)
    digest = hashlib.sha256(raw).hexdigest()
    if Batch.objects.filter(client=c, digest=digest).exists():
        raise ValidationError("File already processed")
    try:
        rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
        if next(rows, None) != header.split(","):
            raise ValidationError("Expected " + header)
        rows = list(rows)
    except (UnicodeError, csv.Error):
        raise ValidationError("Invalid UTF-8 CSV")
    if not 0 < len(rows) <= 50000:
        raise ValidationError("Use 1–50,000 rows per file")
    b = Batch.objects.create(client=c, digest=digest)
    seen = set()
    for i in range(0, len(rows), 500):
        seen.update(
            Sale.objects.filter(
                client=c, ref__in=[r[0] for r in rows[i : i + 500] if r]
            ).values_list("ref", flat=True)
        )
    good = []
    bad = []
    for line, row in enumerate(rows, 2):
        try:
            ref, d, s, k, q, v = row
            if not re.fullmatch("[A-Za-z0-9_-]{1,40}", ref):
                raise ValueError("Invalid ID")
            if ref in seen:
                raise ValueError("Duplicate ID")
            d = date.fromisoformat(d)
            s, k, q, v = map(int, [s, k, q, v])
            if not 1 <= s <= 1000 or not 1 <= k <= 500:
                raise ValueError("Unknown store or SKU")
            if not 1 <= q <= 10000 or v != q * prices[(k - 1) % 10]:
                raise ValueError("Quantity or amount mismatch")
            good.append(
                Sale(
                    batch=b,
                    client=c,
                    ref=ref,
                    date=d,
                    store=s,
                    sku=k,
                    units=q,
                    rupees=v,
                )
            )
            seen.add(ref)
        except ValueError as e:
            reason = (
                str(e)
                if str(e)
                in [
                    "Invalid ID",
                    "Duplicate ID",
                    "Unknown store or SKU",
                    "Quantity or amount mismatch",
                ]
                else "Invalid fields or date"
            )
            bad.append(Error(batch=b, line=line, reason=reason, raw=row))
    Sale.objects.bulk_create(good, batch_size=1000)
    Error.objects.bulk_create(bad, batch_size=500)
    b.accepted = len(good)
    b.rejected = len(bad)
    b.save()
    log(c, user, f"Batch {b.id} · {len(good)} loaded · {len(bad)} rejected")
    if bad:
        ticket(c, user, f"Investigate {len(bad)} rejected rows in batch {b.pk}", "P3")
    return b


def metrics(c):
    sales = Sale.objects.filter(client=c)

    def group(q, key):
        return list(
            q.values(key)
            .annotate(revenue=Sum("rupees"), units=Sum("units"), orders=Count("id"))
            .order_by(key)
        )

    months = group(sales.annotate(month=TruncMonth("date")), "month")
    for m in months:
        m["month"] = str(m["month"])[:7]
    return dict(
        months=months,
        stores=group(sales, "store"),
        products=group(sales, "sku"),
        quality=list(
            Batch.objects.filter(client=c)
            .values("id", "accepted", "rejected")
            .order_by("id")
        ),
    )


def publish(c, user):
    r = Snapshot.objects.create(client=c, data=metrics(c))
    log(c, user, f"Published report #{r.pk}")
    return r
