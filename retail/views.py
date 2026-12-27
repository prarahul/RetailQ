from . import workflow
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.db import transaction
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from .services import *
from .models import Change
from .reports import render_file


from .models import Receipt, PublicationPlan, Product, Store
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from datetime import datetime


def insights(c):
    products = {sku:(cat,brand) for sku,cat,brand in Product.objects.values_list("sku","category__name","brand__name")}
    markets = dict(Store.objects.values_list("code","geography__market__name"))
    totals = {}
    rows = Sale.objects.filter(client=c).annotate(period=TruncMonth("date")).values("period","store","sku").annotate(amount=Sum("rupees"),volume=Sum("units"),orders=Count("pk"))
    for row in rows:
        key = (row["sku"],str(row["period"])[:7],markets.get(row["store"],"Other"),*products.get(row["sku"],("Other","Other")))
        item = totals.setdefault(key,dict(sku=key[0],month=key[1],market=key[2],category=key[3],brand=key[4],revenue=0,units=0,orders=0))
        for field,src in zip(("revenue","units","orders"),("amount","volume","orders")):
            item[field] += row[src]
    return list(totals.values())


@ensure_csrf_cookie
def home(request):
    if not request.user.is_authenticated:
        return render(request, "home.html")
    if request.user.is_staff and request.GET.get("open"):
        from django.shortcuts import redirect
        return redirect("/history/")
    clients = Client.objects.order_by("id")
    if not request.user.is_staff:
        clients = clients.filter(login=request.user)
    key = request.GET.get("client","")
    c = get_object_or_404(clients,pk=int(key)) if key.isdecimal() else clients.first()
    return render(request,"home.html",dict(clients=clients,c=c,page=request.GET.get("page","Overview")))


@csrf_protect
def session(request):
    if request.method == "POST":
        u = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if not u:
            return JsonResponse({"error": "Check username and password"}, status=403)
        login(request, u)
    if request.method == "DELETE":
        logout(request)
    u = request.user
    if not u.is_authenticated:
        return JsonResponse({})
    clients = Client.objects.all() if u.is_staff else Client.objects.filter(login=u)
    return JsonResponse(
        dict(
            user=u.username,
            staff=u.is_staff,
            clients=list(clients.order_by("id").values("id", "name")),
        )
    )


def scope(request, id):
    q = (
        Client.objects.all()
        if request.user.is_staff
        else Client.objects.filter(login=request.user)
    )
    return get_object_or_404(q, pk=id)


@api_view(["GET"])
def download(request, id, rid, fmt):
    c = scope(request, id)
    r = get_object_or_404(Snapshot, pk=rid, client=c)
    res = render_file(r, fmt)
    if not request.user.is_staff and res.status_code == 200:
        Receipt.objects.get_or_create(snapshot=r,defaults={"format":fmt})
    log(c, request.user, f"Download #{rid} · {fmt}")
    return res


@api_view(["GET", "POST"])
@transaction.atomic
def desk(request, id):
    c = scope(request, id)
    u = request.user
    if request.method == "POST":
        d = request.data
        a = d.get("action")
        note = str(d.get("note", "")).strip()[:2000]
        if a in workflow.actions:
            workflow.update(c,u,d,a)
        elif a == "schedule":
            if not u.is_staff:
                raise PermissionDenied()
            try:
                at = datetime.strptime(str(d.get("at")), "%H:%M").time()
            except ValueError:
                raise ValidationError("Enter a valid time")
            enabled = d.get("enabled") == "on"
            PublicationPlan.objects.update_or_create(client=c,defaults=dict(at=at,enabled=enabled))
            log(c,u,f"Daily portal check {at} IST · {'enabled' if enabled else 'paused'}")
        elif a == "new":
            ticket(c, u, note, d.get("priority"))
        elif a == "Request change":
            if not 1 <= len(note) <= 200:
                raise ValidationError(
                    "Describe the requested change in 200 characters or fewer"
                )
            change = Change.objects.create(client=c, summary=note)
            log(c, u, f"Change #{change.pk} requested · {note}")
        elif a in ["Approved", "Declined", "Implemented"]:
            if not u.is_staff:
                raise PermissionDenied()
            change = get_object_or_404(
                Change.objects.select_for_update(), client=c, id=d.get("case")
            )
            if change.status == "Requested" and a in ["Approved", "Declined"] and note:
                change.impact = note
            elif change.status == "Approved" and a == "Implemented" and note:
                change.snapshot = publish(c, u)
            else:
                raise ValidationError("Check state and include decision details")
            change.status = a
            change.save()
            log(c, u, f"Change #{change.pk} {a} · {note}")
        elif a in ["publish", "upload"]:
            if not u.is_staff:
                raise PermissionDenied()
            if a == "publish":
                publish(c, u)
            else:
                f = request.FILES.get("file")
                if not f or f.size > 8000000:
                    raise ValidationError("Select a CSV under 8 MB")
                ingest(c, u, f.read())
        else:
            if not str(d.get("case", "")).isdigit():
                raise ValidationError("Missing case")
            t = get_object_or_404(
                Case.objects.select_for_update(), client=c, pk=d["case"]
            )
            if a == "Comment" and note:
                pass
            elif (
                a in ["Closed", "Reopened"]
                and t.status == "Resolved"
                and not u.is_staff
            ):
                t.status = a
                if a == "Reopened":
                    t.resolved = None
            elif not u.is_staff:
                raise PermissionDenied()
            elif a == "Investigating" and t.status in ["New", "Reopened"]:
                t.status = a
                t.owner = t.owner or u.username
            elif a == "Resolved" and t.status == "Investigating" and note:
                t.status = a
                t.cause = note
                t.resolved = now()
            elif a == "Escalate":
                t.escalated = True
            else:
                raise ValidationError(
                    "Check status and include a resolution or comment"
                )
            t.save()
            log(c, u, f"{a} · {note}", t)
            if a == "Resolved":
                from .delivery import emit

                transaction.on_commit(
                    lambda: emit(
                        c,
                        f"resolved-{t.pk}-{int(t.resolved.timestamp())}",
                        f"Ticket resolved · {c.name} · #{t.pk}",
                        f"Hello {c.name} team,\n\nTicket #{t.pk} ({t.title}) has been resolved.\n\nResolution: {t.cause}\n\nRegards,\nRetailIQ Support",
                    )
                )
    reports = Snapshot.objects.filter(client=c).order_by("-id")
    latest = reports.first()
    data = metrics(c) if u.is_staff else (latest.data if latest else {})
    return Response(
        dict(
            data=data,
            **workflow.workspace(c,u),
            insights=insights(c) if u.is_staff and request.GET.get("analytics") else [],
            current=bool(latest and data == latest.data),
            plan=PublicationPlan.objects.filter(client=c).values().first() if u.is_staff else None,
            changes=list(Change.objects.filter(client=c).order_by("-id").values()),
            cases=list(Case.objects.filter(client=c).order_by("-id").values()),
            events=list(Event.objects.filter(client=c).order_by("-id").values()),
            reports=list(reports.values("id", "created", "receipt__downloaded", "receipt__format")),
            errors=(
                list(
                    Error.objects.filter(batch__client=c)
                    .order_by("-id")
                    .values("batch_id", "line", "reason")[:100]
                )
                if u.is_staff
                else []
            ),
        )
    )
