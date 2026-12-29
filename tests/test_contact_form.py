import smtplib
import unittest
from unittest.mock import Mock, patch

import app as contact_app


class ContactFormTests(unittest.TestCase):
    def setUp(self):
        contact_app.app.config.update(
            TESTING=True,
            MAIL_USERNAME="owner@gmail.com",
            MAIL_PASSWORD="test-app-password",
            CONTACT_RECIPIENT_EMAIL="inbox@example.com",
        )
        self.client = contact_app.app.test_client()
        self.form_data = {
            "name": "Test Customer",
            "email": "customer@example.com",
            "subject": "Order question",
            "message": "Please contact me about my order.",
        }

    def test_form_has_all_fields_and_posts_to_home(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'action="/" method="POST"', response.data)
        for field in (b'name', b'email', b'subject', b'message'):
            self.assertIn(b'name="' + field + b'"', response.data)

    def test_invalid_email_is_rejected_without_sending(self):
        form_data = dict(self.form_data, email="not-an-email")
        with patch("app.smtplib.SMTP") as smtp:
            response = self.client.post("/", data=form_data)

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Enter a valid email address.", response.data)
        smtp.assert_not_called()

    def test_missing_fields_are_rejected_without_sending(self):
        with patch("app.smtplib.SMTP") as smtp:
            response = self.client.post("/", data={})

        self.assertEqual(response.status_code, 400)
        for error in (
            b"Enter your name",
            b"Enter a valid email address",
            b"Enter a subject",
            b"Enter a message",
        ):
            self.assertIn(error, response.data)
        smtp.assert_not_called()

    def test_valid_submission_sends_email_and_shows_success(self):
        smtp = Mock()
        smtp.__enter__ = Mock(return_value=smtp)
        smtp.__exit__ = Mock(return_value=False)
        with patch("app.db.session.add"), patch("app.db.session.commit"), patch(
            "app.smtplib.SMTP", return_value=smtp
        ) as smtp_factory:
            response = self.client.post(
                "/", data=self.form_data, follow_redirects=True
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your message has been sent successfully.", response.data)
        smtp_factory.assert_called_once_with("smtp.gmail.com", 587, timeout=15)
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with("owner@gmail.com", "test-app-password")
        sent_email = smtp.send_message.call_args.args[0]
        self.assertEqual(sent_email["To"], "inbox@example.com")
        self.assertEqual(sent_email["Reply-To"], self.form_data["email"])
        self.assertEqual(sent_email["Subject"], "Contact form: Order question")
        self.assertIn(self.form_data["message"], sent_email.get_content())

    def test_smtp_failure_is_reported_and_preserves_form_values(self):
        smtp = Mock()
        smtp.__enter__ = Mock(return_value=smtp)
        smtp.__exit__ = Mock(return_value=False)
        smtp.login.side_effect = smtplib.SMTPAuthenticationError(535, b"failed")
        with patch("app.db.session.add"), patch("app.db.session.commit"), patch(
            "app.smtplib.SMTP", return_value=smtp
        ), self.assertLogs(contact_app.app.logger, level="ERROR"):
            response = self.client.post("/", data=self.form_data)

        self.assertEqual(response.status_code, 502)
        self.assertIn(b"Your message could not be sent due to an email server error.", response.data)
        self.assertIn(b"Test Customer", response.data)
        self.assertNotIn(b"test-app-password", response.data)

    def test_missing_mail_config_returns_503_with_clear_message(self):
        contact_app.app.config.update(MAIL_USERNAME="", MAIL_PASSWORD="")
        with patch("app.db.session.add"), patch("app.db.session.commit"), patch(
            "app.smtplib.SMTP"
        ) as smtp, self.assertLogs(contact_app.app.logger, level="ERROR") as logs:
            response = self.client.post("/", data=self.form_data)

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"email delivery is not configured yet", response.data)
        self.assertNotIn(b"sent successfully", response.data)
        self.assertNotIn(b"MAIL_PASSWORD", response.data)
        smtp.assert_not_called()
        combined_logs = "\n".join(logs.output)
        self.assertIn("MAIL_USERNAME", combined_logs)
        self.assertIn("MAIL_PASSWORD", combined_logs)

    def test_placeholder_password_is_treated_as_missing_config(self):
        contact_app.app.config.update(
            MAIL_USERNAME="savitakhatal96@gmail.com",
            MAIL_PASSWORD="replace-with-16-char-google-app-password",
        )
        with patch("app.db.session.add"), patch("app.db.session.commit"), patch(
            "app.smtplib.SMTP"
        ) as smtp, self.assertLogs(contact_app.app.logger, level="ERROR") as logs:
            response = self.client.post("/", data=self.form_data)

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"email delivery is not configured yet", response.data)
        self.assertNotIn(b"MAIL_PASSWORD", response.data)
        self.assertIn("MAIL_PASSWORD", "\n".join(logs.output))
        smtp.assert_not_called()

    def test_smtp_auth_error_logs_app_password_hint_without_secret(self):
        smtp = Mock()
        smtp.__enter__ = Mock(return_value=smtp)
        smtp.__exit__ = Mock(return_value=False)
        smtp.login.side_effect = smtplib.SMTPAuthenticationError(535, b"BadCredentials")
        with patch("app.db.session.add"), patch("app.db.session.commit"), patch(
            "app.smtplib.SMTP", return_value=smtp
        ), self.assertLogs(contact_app.app.logger, level="ERROR") as logs:
            response = self.client.post("/", data=self.form_data)

        self.assertEqual(response.status_code, 502)
        combined_logs = "\n".join(logs.output)
        self.assertIn("App Password", combined_logs)
        self.assertNotIn("test-app-password", combined_logs)

    def test_header_injection_in_name_or_email_is_rejected(self):
        bad_data = dict(self.form_data, name="Evil\r\nBcc: spam@example.com")
        with patch("app.smtplib.SMTP") as smtp:
            response = self.client.post("/", data=bad_data)

        self.assertEqual(response.status_code, 400)
        smtp.assert_not_called()


if __name__ == "__main__":
    unittest.main()
