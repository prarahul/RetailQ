import os

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string

from .mailing import (
    REPORT_FORMATS,
    add_report_attachments,
    branded_message,
    email_enabled,
    mark_record_result,
    parse_recipients,
    send_message,
    set_email_enabled,
)
from .models import Client, Dispatch, EmailRecord, Snapshot


def _form_values(data, allow_incomplete=False):
    to = parse_recipients(data.get("to", ""), required=not allow_incomplete)
    cc = parse_recipients(data.get("cc", ""))
    bcc = parse_recipients(data.get("bcc", ""))
    if len(set(address.casefold() for address in to + cc + bcc)) != len(to + cc + bcc):
        raise ValueError("An address cannot appear in more than one recipient field")
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()
    if (
        (not subject and not allow_incomplete)
        or len(subject) > 180
        or "\r" in subject
        or "\n" in subject
    ):
        raise ValueError("Enter a subject of up to 180 characters")
    if (not body and not allow_incomplete) or len(body) > 20000:
        raise ValueError("Enter an email body of up to 20,000 characters")
    client_id = data.get("client", "")
    if not str(client_id).isdecimal():
        raise ValueError("Choose a customer")
    client = get_object_or_404(Client, pk=client_id)
    snapshot_id = data.get("snapshot", "").strip()
    snapshot = None
    if snapshot_id:
        if not snapshot_id.isdecimal():
            raise ValueError("Choose a valid report")
        snapshot = get_object_or_404(Snapshot, pk=snapshot_id, client=client)
    formats = data.getlist("formats") if hasattr(data, "getlist") else []
    if any(fmt not in REPORT_FORMATS for fmt in formats):
        raise ValueError("Choose only PDF, Excel, or PowerPoint report attachments")
    if len(set(formats)) != len(formats):
        raise ValueError("Remove duplicate attachment formats")
    if len(to) + len(cc) + len(bcc) > 50:
        raise ValueError("Use no more than 50 recipients total")
    if formats and not snapshot:
        raise ValueError("Select a customer report before choosing attachments")
    return {
        "client": client,
        "to": ", ".join(to),
        "cc": ", ".join(cc),
        "bcc": ", ".join(bcc),
        "subject": subject,
        "body": body,
        "snapshot": snapshot,
        "attachment_formats": formats,
    }


def _save_record(data, user, record=None):
    if record is None:
        record = EmailRecord(created_by=user)
    for field, value in data.items():
        setattr(record, field, value)
    record.created_by = user
    record.status = EmailRecord.DRAFT
    record.failure_reason = ""
    record.sent = None
    record.save()
    return record


@staff_member_required(login_url="/")
def email_centre(request):
    clients = Client.objects.order_by("name")
    snapshots = Snapshot.objects.select_related("client").order_by("-created")
    record = None
    draft_key = request.GET.get("draft") or (
        request.POST.get("draft_id") if request.method == "POST" else ""
    )
    if draft_key and draft_key.isdecimal():
        record = get_object_or_404(
            EmailRecord.objects.select_related("client", "snapshot"),
            pk=draft_key,
            status=EmailRecord.DRAFT,
        )
    if record is None:
        form = {
            "client": "",
            "to": "",
            "cc": "",
            "bcc": "",
            "subject": "",
            "body": "",
            "snapshot": "",
            "attachment_formats": [],
        }
    else:
        snapshot = record.snapshot
        form = {
            "client": str(record.client.pk),
            "to": record.to,
            "cc": record.cc,
            "bcc": record.bcc,
            "subject": record.subject,
            "body": record.body,
            "snapshot": str(snapshot.pk) if snapshot is not None else "",
            "attachment_formats": record.attachment_formats,
        }
    preview = False
    errors = []

    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "toggle":
            enabled = request.POST.get("enabled") == "yes"
            try:
                set_email_enabled(enabled)
                messages.success(
                    request,
                    "Email sending enabled." if enabled else "Email sending disabled.",
                )
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect("/email/")
        form = {
            "client": request.POST.get("client", ""),
            "to": request.POST.get("to", ""),
            "cc": request.POST.get("cc", ""),
            "bcc": request.POST.get("bcc", ""),
            "subject": request.POST.get("subject", ""),
            "body": request.POST.get("body", ""),
            "snapshot": request.POST.get("snapshot", ""),
            "attachment_formats": request.POST.getlist("formats"),
        }
        try:
            data = _form_values(request.POST, allow_incomplete=action == "save")
            form = {
                "client": str(data["client"].pk),
                "to": data["to"],
                "cc": data["cc"],
                "bcc": data["bcc"],
                "subject": data["subject"],
                "body": data["body"],
                "snapshot": str(data["snapshot"].pk) if data["snapshot"] else "",
                "attachment_formats": data["attachment_formats"],
            }
            if action == "save":
                record = _save_record(data, request.user, record)
                messages.success(request, "Draft saved.")
                return redirect(f"/email/?draft={record.pk}")
            if action == "preview":
                preview = True
            elif action == "send":
                if request.POST.get("confirm") != "yes":
                    raise ValueError("Confirm that you want to send this email")
                if not email_enabled():
                    raise ValueError("Email sending is disabled")
                record = _save_record(data, request.user, record)
                mail = branded_message(
                    data["subject"],
                    data["body"],
                    parse_recipients(data["to"], required=True),
                    parse_recipients(data["cc"]),
                    parse_recipients(data["bcc"]),
                    data["client"],
                )
                add_report_attachments(
                    mail, data["snapshot"], data["attachment_formats"]
                )
                success, reason = send_message(mail)
                mark_record_result(record, success, reason)
                if success:
                    messages.success(request, "Email submitted to the configured backend.")
                else:
                    messages.error(request, reason)
                return redirect("/email/")
            else:
                raise ValueError("Choose Preview, Save draft, or Send")
        except ValueError as exc:
            errors.append(str(exc))

    history = EmailRecord.objects.select_related("client", "created_by").order_by("-created")[:50]
    dispatch_history = Dispatch.objects.select_related("client").order_by("-created")[:50]
    selected_client_name = (
        Client.objects.filter(pk=form["client"])
        .values_list("name", flat=True)
        .first()
        if form["client"]
        else None
    )
    context = {
        "page": "Email",
        "clients": clients,
        "snapshots": snapshots,
        "form": form,
        "draft_id": record.pk if record and record.status == EmailRecord.DRAFT else "",
        "preview": preview,
        "preview_greeting": (
            f"Hello {selected_client_name} team" if selected_client_name else "Hello"
        ),
        "errors": errors,
        "history": history,
        "email_enabled": email_enabled(),
        "dispatch_mode": os.getenv("RETAILIQ_DISPATCH_MODE", "normal"),
        "offline_mode": os.getenv("RETAILIQ_LOCAL") == "1",
        "email_locked": os.getenv("RETAILIQ_EMAIL_LOCK") == "1" or os.getenv("RETAILIQ_PUBLIC") == "1",
        "smtp_configured": bool(
            os.getenv("RETAILIQ_LOCAL") != "1"
            and os.getenv("SMTP_USER")
            and os.getenv("SMTP_PASSWORD")
        ),
        "report_formats": REPORT_FORMATS,
        "preview_html": render_to_string(
            "retail/email/message.html",
            {
                "greeting": f"Hello {selected_client_name} team" if selected_client_name else "Hello",
                "body": form["body"],
                "subject": form["subject"],
            },
        ) if preview else "",
        "dispatch_history": dispatch_history,
    }
    return render(request, "email_centre.html", context)
