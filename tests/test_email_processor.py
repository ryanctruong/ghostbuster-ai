import unittest
from unittest.mock import Mock, patch

with patch("integrations.gmail.init_service"), patch("integrations.sheets.init_service"), patch("integrations.gemini.init_client"):
    import services.email_processor as ep


class EmailProcessorTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(patch.object(ep, "processing"))
        self.gmail = self.enterContext(patch.object(ep, "gmail"))
        self.sheet = self.enterContext(patch.object(ep, "sheet"))
        self.match = self.enterContext(patch.object(ep.matcher, "match_company"))
        self.classify = self.enterContext(patch.object(ep.classifier, "classify_email"))
        service = self.enterContext(patch.object(ep, "GMAIL_SERVICE"))
        service.users.return_value.getProfile.return_value.execute.return_value = {
            "emailAddress": "test@example.com"
        }
        self.record = {
            "status": "classified", "sheet_updated_at": None,
            "match_result": {"row_number": 2},
            "classification_result": {"classification": "Interview"},
        }
        self.db.get_or_create.return_value = self.record

    def test_sheet_success_is_saved_before_marking_read_and_completion(self):
        calls = Mock()
        calls.attach_mock(self.sheet.update_dropdown, "sheet")
        calls.attach_mock(self.db.mark_sheet_updated, "save_sheet")
        calls.attach_mock(self.gmail.mark_as_read, "read")
        calls.attach_mock(self.db.mark_completed, "complete")
        ep.process_email("message1")
        self.assertEqual([c[0] for c in calls.mock_calls], ["sheet", "save_sheet", "read", "complete"])

    def test_failed_sheet_update_leaves_email_unread(self):
        self.sheet.update_dropdown.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            ep.process_email("message1")
        self.gmail.mark_as_read.assert_not_called()
        self.db.mark_sheet_updated.assert_not_called()
        self.db.mark_completed.assert_not_called()

    def test_read_failure_resumes_without_repeating_sheet_or_llms(self):
        self.gmail.mark_as_read.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            ep.process_email("message1")
        self.db.mark_sheet_updated.assert_called_once()
        self.db.mark_completed.assert_not_called()
        self.record["sheet_updated_at"] = "saved timestamp"
        self.gmail.mark_as_read.side_effect = None
        self.sheet.reset_mock()
        self.gmail.fetch_message.reset_mock()
        ep.process_email("message1")
        self.sheet.update_dropdown.assert_not_called()
        self.gmail.fetch_message.assert_not_called()
        self.match.assert_not_called()
        self.classify.assert_not_called()
        self.db.mark_completed.assert_called_once()

    def test_no_match_or_na_remains_unread(self):
        for no_match in (True, False):
            with self.subTest(no_match=no_match):
                self.record["match_result"] = {"row_number": None if no_match else 2}
                self.record["classification_result"] = {"classification": "N/A"}
                ep.process_email("message1")
        self.gmail.mark_as_read.assert_not_called()
        self.sheet.update_dropdown.assert_not_called()

    def test_completed_email_is_skipped(self):
        self.record["status"] = "completed"
        ep.process_email("message1")
        self.gmail.mark_as_read.assert_not_called()
        self.sheet.update_dropdown.assert_not_called()
