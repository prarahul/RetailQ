"""One dispatch per event. SMTP submission requires explicit server configuration."""
import os
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.utils import timezone
from .models import Dispatch, Case, Account
from .mailing import (
    REPORT_FORMATS,
    add_report_attachments,
    branded_message,
    email_enabled,
    send_message,
)

def recipient(d):
    if d.snapshot_id:
        address = os.environ.get(f'REPORT_TO_{d.client_id}', '')
    elif d.key.startswith("quality-run-"):
        address = os.environ.get(
            f'DATA_QUALITY_TO_{d.client_id}',
            os.environ.get('DATA_QUALITY_TO', ''),
        )
    elif d.key.startswith(("ticket-", "resolved-")):
        address = os.environ.get(f'TICKET_TO_{d.client_id}', '')
    else:
        address = os.environ.get(f'SLA_TO_{d.client_id}', os.environ.get('SLA_TO', ''))
    if not address:
        address = Account.objects.filter(client=d.client).values_list('contact', flat=True).first() or ''
    return address

def message(d,to):
    body = d.body
    if d.snapshot_id:
        months = d.snapshot.data.get("months", [])
        revenue = sum(int(row.get("revenue", 0)) for row in months)
        units = sum(int(row.get("units", 0)) for row in months)
        orders = sum(int(row.get("orders", 0)) for row in months)
        body += (
            f"\n\nReport summary: {len(months)} periods, INR {revenue:,} revenue, "
            f"{units:,} units, and {orders:,} orders."
        )
    mail=branded_message(d.title,body,to=[to],client=d.client)
    if d.snapshot_id:
        add_report_attachments(mail,d.snapshot,REPORT_FORMATS)
    return mail

def submit(d):
    if os.getenv("RETAILIQ_LOCAL")=="1":
        from local_checks import save_mail
        save_mail(settings.BASE_DIR,message(d,'preview@example.invalid').message().as_bytes(),f"dispatch-{d.pk}")
        Dispatch.objects.filter(pk=d.pk).update(status='Local inbox')
        return
    mode=os.getenv('RETAILIQ_DISPATCH_MODE','normal')
    if mode=='preview':
        return
    # For the connected portfolio demo only, send newly generated automation to the authenticated sender.
    to=settings.EMAIL_HOST_USER if mode=='self' else recipient(d) if mode=='normal' else ''
    if not (to and settings.EMAIL_HOST and email_enabled()):
        return
    if not Dispatch.objects.filter(pk=d.pk,status='Preview').update(
        status='Submitting', recipient=to
    ):
        return
    try:
        validate_email(to)
        validate_email(settings.DEFAULT_FROM_EMAIL)
        ok, _=send_message(message(d,to))
        status='SMTP accepted' if ok else 'Check SMTP'
    except DjangoValidationError:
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
