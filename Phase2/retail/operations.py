from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404
from django.db.models import F, Sum
from . import models as db


@staff_member_required
def operations(request):
    clients = db.Client.objects.order_by("id")
    key = request.GET.get("client")
    if key and not key.isdecimal():
        from django.http import Http404

        raise Http404
    c = get_object_or_404(clients, pk=key) if key else clients.first()
    contract = get_object_or_404(db.CustomerContract, client=c)
    tickets = db.HistoricalTicket.objects.filter(client=c)
    feedback = db.CustomerFeedback.objects.filter(ticket__client=c)
    logs = db.DeliveryLog.objects.filter(schedule__report__contract=contract)
    totals = {
        "On-time delivery": (
            logs.filter(delivered__lte=F("due")).count(),
            logs.count(),
        ),
        "Resolution SLA": (
            tickets.filter(resolved__lte=F("due")).count(),
            tickets.count(),
        ),
        "CSAT": (feedback.filter(rating__gte=4).count(), feedback.count()),
    }
    scores = []
    for k in db.BusinessKPI.objects.filter(plan__contract=contract).order_by("metric"):
        hit, all_count = totals[k.metric]
        scores.append(
            (
                k.metric,
                hit,
                all_count,
                k.target_pct,
                round(100 * hit / all_count, 2),
                100 * hit >= k.target_pct * all_count,
            )
        )
    sales = db.Sale.objects.filter(client=c)

    def split(key, model, field):
        lookup = dict(model.objects.values_list("pk", field))
        sums = {}
        for row in sales.values(key).annotate(amount=Sum("rupees")):
            label = lookup[row[key]]
            sums[label] = sums.get(label, 0) + row["amount"]
        return [
            (k, format(v, ","))
            for k, v in sorted(sums.items(), key=lambda pair: -pair[1])
        ]

    sections = [
        ("Market", split("store", db.Store, "geography__market__name")),
        ("Category", split("sku", db.Product, "category__name")),
        ("Brand", split("sku", db.Product, "brand__name")),
    ]
    return render(
        request,
        "operations.html",
        dict(
            customer=c,
            clients=clients,
            contract=contract,
            scores=scores,
            sections=sections,
        ),
    )
