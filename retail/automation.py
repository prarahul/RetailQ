from django.utils import timezone
from django.db import transaction
from .models import PublicationPlan, Client
from .quality import audit
from .services import publish, log


@transaction.atomic
def run_plan(pk):
    plan = PublicationPlan.objects.select_for_update().get(pk=pk)
    local = timezone.localtime()
    if not plan.enabled or local.time() < plan.at or plan.last_day == local.date():
        return
    c = Client.objects.select_for_update().get(pk=plan.client_id)
    summary = audit(c)[0]
    if any(summary[k] for k in ('missing', 'unexpected', 'mismatched')):
        plan.result = 'Held for data quality review'
    elif summary['report_current']:
        plan.result = 'Already current'
    else:
        report = publish(c, 'scheduler')
        from .delivery import emit
        transaction.on_commit(lambda: emit(c,f"report-{report.pk}",f"{c.name} · Report #{report.pk}","Your scheduled report is available in the portal. The PDF is attached.",report))
        plan.result = f'Published #{report.pk} to portal'
    plan.last_day = local.date()
    plan.save()
    log(c, 'scheduler', plan.result)
