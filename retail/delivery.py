"""One dispatch per event. SMTP submission requires explicit server configuration."""
import os
from datetime import timedelta
from django.core.mail import EmailMessage
from django.conf import settings
from django.core.validators import validate_email
from django.utils import timezone
from .models import Dispatch,Case,Snapshot
from .reports import render_file

def recipient(d):
    var=f'REPORT_TO_{d.client_id}' if d.snapshot_id else 'SLA_TO'
    return os.environ.get(var,'')

def message(d,to):
    mail=EmailMessage(d.title,d.body,to=[to])
    if d.snapshot_id:
        mail.attach(f'report-{d.snapshot_id}.pdf',render_file(d.snapshot,'pdf').content,'application/pdf')
    return mail

def submit(d):
    if os.getenv("RETAILIQ_LOCAL")=="1":
        from local_checks import save_mail
        result='Local inbox'
        try:
            save_mail(settings.BASE_DIR,message(d,'preview@example.invalid').message().as_bytes(),f"dispatch-{d.pk}")
        except Exception:
            result='Check local inbox'
        Dispatch.objects.filter(pk=d.pk).update(status=result)
        return
    to=recipient(d)
    if not (to and settings.EMAIL_HOST and os.getenv('RETAILIQ_SEND')=='YES'):
        return
    if not Dispatch.objects.filter(pk=d.pk,status='Preview').update(status='Submitting'):
        return
    try:
        validate_email(to)
        validate_email(settings.DEFAULT_FROM_EMAIL)
        if settings.DEFAULT_FROM_EMAIL.endswith('.invalid'):
            raise ValueError()
        ok=message(d,to).send()
        status='SMTP accepted' if ok else 'Check SMTP'
    except Exception:
        status='Check SMTP'
    Dispatch.objects.filter(pk=d.pk).update(status=status)

def emit(client,key,title,body,snapshot=None):
    d,new=Dispatch.objects.get_or_create(key=key,defaults=dict(client=client,title=title,body=body,snapshot=snapshot))
    if new:
        submit(d)
    return d

def scan():
    now=timezone.now()
    for case in Case.objects.filter(resolved=None,due__lte=now+timedelta(hours=2)).select_related('client'):
        phase='Overdue' if case.due<=now else 'Due soon'
        due=timezone.localtime(case.due).strftime('%d %b %Y %H:%M IST')
        emit(case.client,f'{phase}-{case.pk}-{case.due.timestamp()}',
             f'{phase} · {case.client.name} · Case #{case.pk}',
             f'{case.priority} · {case.title}\nDeadline {due}\nOwner {case.owner or "Unassigned"}')
