from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from .services import *
from .models import Change
from .reports import render_file


@ensure_csrf_cookie
def home(request):
    return render(request, "home.html")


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
        if a == "new":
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
                t.owner = u.username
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
    reports = Snapshot.objects.filter(client=c).order_by("-id")
    latest = reports.first()
    data = metrics(c) if u.is_staff else (latest.data if latest else {})
    return Response(
        dict(
            data=data,
            changes=list(Change.objects.filter(client=c).order_by("-id").values()),
            cases=list(Case.objects.filter(client=c).order_by("-id").values()),
            events=list(Event.objects.filter(client=c).order_by("-id").values()[:100]),
            reports=list(reports.values("id", "created")),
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
