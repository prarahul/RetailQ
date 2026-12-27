import os
import smtplib
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings

from .delivery import emit
from .mailing import email_enabled, set_email_enabled
from .models import Client, Dispatch, EmailRecord, Snapshot


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_HOST="localhost",
    DEFAULT_FROM_EMAIL="retailiq@example.test",
)
class EmailCentreTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user("analyst", password="test-pass", is_staff=True)
        self.customer_user = User.objects.create_user("customer", password="test-pass")
        self.client_record = Client.objects.create(
            name="Orchard", login=self.customer_user
        )
        self.snapshot = Snapshot.objects.create(
            client=self.client_record, data={"months": []}
        )
        self.client.force_login(self.staff)
        mail.outbox.clear()

    def payload(self, **overrides):
        data = {
            "action": "preview",
            "client": str(self.client_record.pk),
            "to": "buyer@example.test",
            "cc": "copy@example.test",
            "bcc": "archive@example.test",
            "subject": "Monthly report",
            "body": "Your report is ready.",
            "snapshot": str(self.snapshot.pk),
            "formats": ["pdf", "xlsx"],
        }
        data.update(overrides)
        return data

    @patch.dict(os.environ, {"RETAILIQ_SEND": "YES"}, clear=False)
    def test_staff_preview_and_confirmed_send_includes_pdf_and_excel(self):
        preview = self.client.post("/email/", self.payload())
        self.assertEqual(preview.status_code, 200)
        self.assertContains(preview, "Preview before sending")
        self.assertEqual(len(mail.outbox), 0)
        response = self.client.post(
            "/email/",
            self.payload(action="send", confirm="yes"),
        )
        self.assertRedirects(response, "/email/")
        self.assertEqual(len(mail.outbox), 1)
        record = EmailRecord.objects.get()
        self.assertEqual(record.status, EmailRecord.SENT)
        self.assertEqual(mail.outbox[0].cc, ["copy@example.test"])
        self.assertEqual(mail.outbox[0].bcc, ["archive@example.test"])
        self.assertEqual(len(mail.outbox[0].attachments), 2)
        self.assertTrue(mail.outbox[0].attachments[0][1].startswith(b"%PDF"))
        self.assertTrue(mail.outbox[0].attachments[1][1].startswith(b"PK"))

    @patch.dict(os.environ, {"RETAILIQ_SEND": "NO"}, clear=False)
    def test_manual_send_is_disabled_without_confirmation_and_staff(self):
        response = self.client.post(
            "/email/",
            self.payload(action="send", confirm="yes"),
        )
        self.assertContains(response, "Email sending is disabled")
        self.assertEqual(EmailRecord.objects.count(), 0)
        self.client.force_login(self.customer_user)
        self.assertEqual(self.client.get("/email/").status_code, 302)

    @patch.dict(os.environ, {"RETAILIQ_SEND": "NO"}, clear=False)
    def test_incomplete_draft_is_saved_and_can_be_reopened(self):
        response = self.client.post(
            "/email/",
            {
                "action": "save",
                "client": str(self.client_record.pk),
                "subject": "",
                "body": "",
            },
        )
        draft = EmailRecord.objects.get()
        self.assertEqual(draft.status, EmailRecord.DRAFT)
        self.assertRedirects(response, f"/email/?draft={draft.pk}")
        reopened = self.client.get(f"/email/?draft={draft.pk}")
        self.assertContains(reopened, f'name="draft_id" value="{draft.pk}"')

    @patch.dict(os.environ, {"RETAILIQ_SEND": "YES"}, clear=False)
    def test_control_can_explicitly_disable_environment_enabled_mail(self):
        set_email_enabled(False)
        self.assertFalse(email_enabled())
        response = self.client.post(
            "/email/",
            self.payload(action="send", confirm="yes"),
        )
        self.assertContains(response, "Email sending is disabled")
        self.assertEqual(mail.outbox, [])

    @patch.dict(os.environ, {"RETAILIQ_SEND": "YES"}, clear=False)
    def test_authentication_failure_is_audited_without_credentials(self):
        secret = "test-only-app-password"
        with override_settings(EMAIL_HOST_PASSWORD=secret), patch(
            "retail.mailing.EmailMultiAlternatives.send",
            side_effect=smtplib.SMTPAuthenticationError(535, b"authentication failed"),
        ):
            response = self.client.post(
                "/email/", self.payload(action="send", confirm="yes")
            )
        record = EmailRecord.objects.get()
        self.assertEqual(record.status, EmailRecord.FAILED)
        self.assertEqual(record.failure_reason, "SMTP authentication failed")
        self.assertNotIn(secret, record.failure_reason)
        self.assertNotIn(secret, response.content.decode())

    def test_report_attachment_must_belong_to_selected_customer(self):
        other_user = User.objects.create_user("other")
        other = Client.objects.create(name="Other", login=other_user)
        foreign_snapshot = Snapshot.objects.create(client=other, data={"months": []})
        response = self.client.post(
            "/email/",
            self.payload(snapshot=str(foreign_snapshot.pk)),
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(EmailRecord.objects.count(), 0)
        self.assertEqual(mail.outbox, [])

    @patch.dict(os.environ, {"RETAILIQ_SEND": "YES"}, clear=False)
    def test_automated_report_dispatch_is_deduplicated(self):
        with patch.dict(
            os.environ,
            {f"REPORT_TO_{self.client_record.pk}": "buyer@example.test"},
            clear=False,
        ):
            for _ in range(2):
                emit(
                    self.client_record,
                    "report-once",
                    "Scheduled report",
                    "Your report is ready.",
                    self.snapshot,
                )
        self.assertEqual(Dispatch.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            [attachment[0].rsplit(".", 1)[-1] for attachment in mail.outbox[0].attachments],
            ["pdf", "xlsx", "pptx"],
        )
