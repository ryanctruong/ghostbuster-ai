import base64
import json
from datetime import datetime, timezone
import unittest
from unittest.mock import patch

# The processing module initializes clients at import time; avoid live credentials.
with patch("integrations.gmail.init_service"), patch("integrations.sheets.init_service"), patch("integrations.gemini.init_client"):
    from app import app
from db.mailbox_state import MailboxBusyError


class HttpEndpointTests(unittest.TestCase):
    def setUp(self):
        self.processor = self.enterContext(patch("app.mp.process_mailbox"))
        self.init_gmail = self.enterContext(patch("app.gmail.init_service"))
        self.gmail_service = self.init_gmail.return_value
        self.app = app
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def envelope(self, email="test@example.com", history_id="123"):
        data = json.dumps({"emailAddress": email, "historyId": history_id}).encode()
        return {"message": {"data": base64.b64encode(data).decode()}}

    def test_success_waits_for_processor_and_acknowledges(self):
        response = self.client.post("/api/process-mail", json=self.envelope())
        self.assertEqual(response.status_code, 200)
        self.processor.assert_called_once_with(self.gmail_service, "test@example.com")

    def test_numeric_history_id_is_accepted(self):
        response = self.client.post("/api/process-mail", json=self.envelope(history_id=123))
        self.assertEqual(response.status_code, 200)

    def test_malformed_payloads_do_not_process(self):
        for payload in (None, [], {}, {"message": []}, {"message": {"data": "!"}},
                        {"message": {"data": "W10="}}, self.envelope(email="")):
            with self.subTest(payload=payload):
                response = self.client.post("/api/process-mail", json=payload)
                self.assertEqual(response.status_code, 400)
        self.processor.assert_not_called()
        self.init_gmail.assert_not_called()

    def test_credential_failure_requests_retry(self):
        self.init_gmail.side_effect = RuntimeError("sensitive credentials")
        response = self.client.post("/api/process-mail", json=self.envelope())
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"sensitive credentials", response.data)
        self.processor.assert_not_called()

    def test_busy_mailbox_requests_retry(self):
        self.processor.side_effect = MailboxBusyError()
        response = self.client.post("/api/process-mail", json=self.envelope())
        self.assertEqual(response.status_code, 503)

    def test_processing_failure_is_not_acknowledged_or_exposed(self):
        self.processor.side_effect = RuntimeError("sensitive details")
        response = self.client.post("/api/process-mail", json=self.envelope())
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"sensitive details", response.data)

    def test_health_does_not_process(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.processor.assert_not_called()
        self.init_gmail.assert_not_called()

    def test_watch_renewal_returns_saved_expiration_without_processing(self):
        expiration = datetime(2026, 12, 13, tzinfo=timezone.utc)
        with patch("app.watch.watch_mailbox", return_value={"watch_expires_at": expiration}) as renew:
            response = self.client.post("/api/renew-watch")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "renewed", "watch_expires_at": expiration.isoformat()})
        renew.assert_called_once_with()
        self.processor.assert_not_called()

    def test_failed_watch_renewal_returns_retryable_error(self):
        with patch("app.watch.watch_mailbox", side_effect=RuntimeError("secret details")):
            response = self.client.post("/api/renew-watch")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn(b"secret details", response.data)
        self.processor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
