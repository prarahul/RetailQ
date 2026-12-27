import io
import numpy as np
import pandas as pd
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from django.db import transaction
from django.db.models import Count, F
from django.conf import settings
from .models import Client, Sale, Error, Snapshot, QualityRun, Case, Batch
from .services import ticket, log

FIELDS = "ref date store sku units rupees".split()


def control(name, scale):
    j = ["Orchard", "Harbour", "Cedar", "Willow", "Summit"].index(name)
    i = np.arange(200000 if scale else 5000)
    sku = i % (500 if scale else 10)
    units = 1 + j + (i // 500 % 6 if scale else 0)
    dates = (
        pd.Timestamp("2024-01-01") + pd.to_timedelta(i * 37 % 1095, unit="D")
        if scale
        else pd.to_datetime(
            dict(
                year=2026,
                month=1 + (i >= 1000).astype(int) + (i >= 3000),
                day=1 + i % 28,
            )
        )
    )
    return pd.DataFrame(
        dict(
            ref=["T" + str(v) for v in i],
            date=dates,
            store=1 + (i * 73 % 1000 if scale else i // 10 % 10),
            sku=sku + 1,
            units=units,
            rupees=np.array([45, 60, 90, 100, 120, 150, 180, 200, 240, 315])[sku % 10]
            * units,
        )
    ).set_index("ref")


def pct(a, b):
    return round(100 * a / b, 2) if b else None


def audit(c):
    scale = str(settings.DATABASES["default"]["NAME"]).endswith("scale.sqlite3")
    expected = control(c.name, scale)
    actual = pd.DataFrame.from_records(
        Sale.objects.filter(client=c).values_list(*FIELDS).iterator(), columns=FIELDS
    ).set_index("ref")
    actual["date"] = pd.to_datetime(actual.date)
    common = expected.index.intersection(actual.index)
    missing = expected.index.difference(actual.index)
    extra = actual.index.difference(expected.index)
    diff = expected.loc[common].ne(actual.loc[common])
    wrong = diff.index[diff.any(axis=1)]
    reasons = list(
        Error.objects.filter(batch__client=c)
        .values("reason")
        .annotate(count=Count("id"))
        .order_by("reason")
    )
    bad = sum(x["count"] for x in reasons)
    latest = Snapshot.objects.filter(client=c).order_by("-pk").first()
    published = {x["month"]: x for x in latest.data["months"]} if latest else {}

    def monthly(df):
        return (
            df.groupby(df.date.dt.strftime("%Y-%m"))
            .agg(
                revenue=("rupees", "sum"),
                orders=("sku", "size"),
                units=("units", "sum"),
            )
            .to_dict("index")
        )

    plan, live = monthly(expected), monthly(actual)
    periods = []
    for m in sorted(set(plan) | set(live) | set(published)):
        row = live.get(m, {})
        value = int(row.get("revenue", 0))
        target = int(plan.get(m, {}).get("revenue", 0))
        ok = bool(row) and all(row[k] == published.get(m, {}).get(k) for k in row)
        periods.append(
            dict(
                month=m,
                expected=target,
                loaded=value,
                gap=value - target,
                published=published.get(m, {}).get("revenue"),
                aligned=ok,
            )
        )
    daily = actual.groupby("date").rupees.sum().sort_index().astype(float)
    base = daily.shift().rolling(14, min_periods=7)
    median = base.median()
    mad = base.apply(lambda a: np.median(abs(a - np.median(a))), raw=True)
    flags = daily[
        (daily - median).abs() > np.maximum(4 * 1.4826 * mad, median.abs() * 0.25)
    ]
    anomalies = [
        dict(day=str(d.date()), amount=int(v), baseline=int(median[d]))
        for d, v in flags.items()
    ]
    lag = (
        max(0, (expected.date.max() - actual.date.max()).days) if len(actual) else None
    )
    summary = dict(
        expected=len(expected),
        accepted=len(actual),
        rejected=bad,
        missing=len(missing),
        unexpected=len(extra),
        mismatched=len(wrong),
        completeness=pct(len(common), len(expected)),
        accuracy=pct(len(common) - len(wrong), len(common)),
        acceptance=pct(len(actual), len(actual) + bad),
        lag_days=lag,
        cutoff=str(expected.date.max().date()),
        latest=str(actual.date.max().date()) if len(actual) else None,
        report=latest.pk if latest else None,
        report_current=all(x["aligned"] for x in periods),
        flags=len(flags),
        variance=int(actual.rupees.sum() - expected.rupees.sum()),
    )
    exceptions = (
        [(x, "Missing") for x in missing]
        + [(x, "Unexpected") for x in extra]
        + [(x, ", ".join(diff.columns[diff.loc[x]])) for x in wrong]
    )
    return summary, periods, reasons, anomalies, exceptions


@transaction.atomic
def save_run(c, user, s):
    Client.objects.select_for_update().get(pk=c.pk)
    issue = None
    if s["missing"] + s["mismatched"] + s["unexpected"]:
        title = "Reconcile transactions against source controls"
        issue = Case.objects.filter(
            client=c, title=title, status__in=["New", "Investigating", "Reopened"]
        ).first() or ticket(c, user, title, "P2")
        log(
            c,
            user,
            f"Missing {s['missing']}, unexpected {s['unexpected']}, mismatched {s['mismatched']}. Variance INR {s['variance']}.",
            issue,
        )
    r = QualityRun.objects.create(
        client=c, analyst=user.username, result=s, issue=issue
    )
    log(c, user, f"Quality run #{r.pk} saved")
    if s["missing"] or s["unexpected"] or s["mismatched"] or s["rejected"] or s["flags"]:
        from .delivery import emit

        details = (
            f"Quality run #{r.pk} for {c.name}: {s['missing']} missing, "
            f"{s['unexpected']} unexpected, {s['mismatched']} mismatched, "
            f"{s['rejected']} rejected rows, and {s['flags']} anomalies."
        )
        transaction.on_commit(
            lambda: emit(
                c,
                f"quality-run-{r.pk}",
                f"Data quality alert · {c.name} · Run #{r.pk}",
                details,
            )
        )
    return r


def workbook(c, s, months, reasons, alerts, exceptions):
    out = io.BytesIO()
    rejects = Error.objects.filter(batch__client=c).values("batch_id", "line", "reason")
    with pd.ExcelWriter(
        out,
        engine="xlsxwriter",
        engine_kwargs={
            "options": {"strings_to_formulas": False, "strings_to_urls": False}
        },
    ) as w:
        heading = w.book.add_format(
            {"bg_color": "#10344C", "font_color": "white", "bold": True}
        )
        for name, df in [
            (
                "Summary",
                pd.DataFrame(
                    [("client", c.name), *s.items()], columns=["Metric", "Value"]
                ),
            ),
            ("Monthly", pd.DataFrame(months)),
            ("Exceptions", pd.DataFrame(exceptions, columns=["Reference", "Issue"])),
            (
                "Rejections",
                pd.DataFrame(list(rejects), columns=["batch_id", "line", "reason"]),
            ),
            ("Outliers", pd.DataFrame(alerts, columns=["day", "amount", "baseline"])),
        ]:
            df.to_excel(w, sheet_name=name, index=False, header=False, startrow=1)
            sheet = w.sheets[name]
            sheet.write_row(0, 0, list(df.columns), heading)
            sheet.freeze_panes(1, 0)
            sheet.set_column(0, len(df.columns) - 1, 24)
            sheet.set_column(1, 1, 40)
            if len(df):
                sheet.autofilter(0, 0, len(df), len(df.columns) - 1)
    return HttpResponse(
        out.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="Quality-{c.pk}.xlsx"'},
    )


@staff_member_required
def quality(request):
    clients = Client.objects.filter(
        name__in=["Orchard", "Harbour", "Cedar", "Willow", "Summit"]
    ).order_by("id")
    key = request.GET.get("client", "")
    if key and not key.isdecimal():
        raise Http404
    c = get_object_or_404(clients, pk=key) if key else clients.first()
    if not c:
        raise Http404
    s, months, reasons, alerts, exceptions = audit(c)
    if request.method == "POST":
        if request.POST.get("action") == "import":
            from .services import ingest
            from rest_framework.exceptions import ValidationError

            f = request.FILES.get("file")
            if not f or f.size > 8000000:
                return HttpResponse("Choose a CSV under 8 MB.", status=400)
            try:
                with transaction.atomic():
                    ingest(c, request.user, f.read())
                    save_run(c, request.user, audit(c)[0])
            except ValidationError as e:
                return redirect(
                    f"/quality/?client={c.pk}&message="
                    + ("duplicate" if "already processed" in str(e) else "invalid")
                )
        else:
            save_run(c, request.user, s)
        return redirect(f"/quality/?client={c.pk}&message=saved")
    if request.GET.get("xlsx"):
        return workbook(c, s, months, reasons, alerts, exceptions)
    history = QualityRun.objects.filter(client=c).order_by("-id")[:10]
    return render(
        request,
        "quality.html",
        dict(
            c=c,
            clients=clients,
            s=s,
            months=months,
            reasons=reasons,
            alerts=alerts[:30],
            exceptions=exceptions[:20],
            history=history,
            message=request.GET.get("message"),
        ),
    )
