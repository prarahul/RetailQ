import logging
import os
import re
import smtplib

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.template.loader import render_to_string
from django.utils import timezone

from .models import EmailControl

logger = logging.getLogger(__name__)
REPORT_FORMATS = ("pdf", "xlsx", "pptx")


def email_enabled():
    if os.getenv("RETAILIQ_LOCAL") == "1" or os.getenv("RETAILIQ_EMAIL_LOCK") == "1" or os.getenv("RETAILIQ_PUBLIC") == "1":
        return False
    control = EmailControl.objects.filter(pk=1).first()
    if control:
        return control.enabled
    return os.getenv("RETAILIQ_SEND") == "YES"


def set_email_enabled(enabled):
    if enabled and (os.getenv("RETAILIQ_LOCAL") == "1" or os.getenv("RETAILIQ_EMAIL_LOCK") == "1" or os.getenv("RETAILIQ_PUBLIC") == "1"):
        raise ValueError("External email is locked in this deployment")
    if enabled and (
        settings.EMAIL_HOST != "smtp.gmail.com"
        or settings.EMAIL_PORT != 587
        or not settings.EMAIL_USE_TLS
        or not settings.EMAIL_HOST_USER
        or not settings.EMAIL_HOST_PASSWORD
    ):
        raise ValueError("Configure Gmail SMTP credentials before enabling email")
    control, _ = EmailControl.objects.update_or_create(
        pk=1, defaults={"enabled": bool(enabled)}
    )
    return control


def parse_recipients(value, required=False):
    addresses = [
        address.strip()
        for address in re.split(r"[,;\n]+", value or "")
        if address.strip()
    ]
    if required and not addresses:
        raise ValueError("Add at least one recipient")
    if len(addresses) > 25:
        raise ValueError("Use no more than 25 addresses in each recipient field")
    for address in addresses:
        try:
            validate_email(address)
        except DjangoValidationError:
            raise ValueError("Enter valid email addresses") from None
    if len({address.casefold() for address in addresses}) != len(addresses):
        raise ValueError("Remove duplicate addresses from each recipient field")
    return addresses


def branded_message(subject, body, to, cc=None, bcc=None, client=None):
    greeting = f"Hello {client.name} team" if client else "Hello"
    text = f"{greeting},\n\n{body.strip()}\n\nRegards,\nRetailIQ Team"
    html = render_to_string(
        "retail/email/message.html",
        {"greeting": greeting, "body": body.strip(), "subject": subject},
    )
    message = EmailMultiAlternatives(
        subject,
        text,
        settings.DEFAULT_FROM_EMAIL,
        to=to,
        cc=cc or [],
        bcc=bcc or [],
    )
    message.attach_alternative(html, "text/html")
    return message


def add_report_attachments(message, snapshot, formats):
    if not snapshot or not formats:
        return
    from .reports import render_file

    content_types = {
        "pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }
    for fmt in formats:
        if fmt not in REPORT_FORMATS:
            raise ValueError("Unsupported report attachment format")
        rendered = render_file(snapshot, fmt)
        message.attach(
            f"RetailIQ-{snapshot.client_id}-{snapshot.pk}.{fmt}",
            rendered.content,
            content_types[fmt],
        )


def send_message(message):
    if not email_enabled():
        return False, "Email sending is disabled"
    smtp_backend = settings.EMAIL_BACKEND.endswith("smtp.EmailBackend")
    if smtp_backend and (
        settings.EMAIL_HOST != "smtp.gmail.com"
        or settings.EMAIL_PORT != 587
        or not settings.EMAIL_USE_TLS
        or not settings.EMAIL_HOST_USER
        or not settings.EMAIL_HOST_PASSWORD
    ):
        return False, "Gmail SMTP is not configured"
    try:
        sent = message.send(fail_silently=False)
    except smtplib.SMTPAuthenticationError:
        logger.warning("Email delivery failed: SMTP authentication rejected")
        return False, "SMTP authentication failed"
    except (smtplib.SMTPException, OSError, TimeoutError) as exc:
        logger.warning("Email delivery failed: %s", type(exc).__name__)
        return False, "Email delivery failed"
    return (True, "") if sent else (False, "Email backend did not accept the message")


def mark_record_result(record, success, reason=""):
    record.status = record.SENT if success else record.FAILED
    record.failure_reason = "" if success else reason[:80]
    record.sent = timezone.now() if success else None
    record.save(update_fields=["status", "failure_reason", "sent"])
