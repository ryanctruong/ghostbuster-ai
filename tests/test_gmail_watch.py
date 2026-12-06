import unittest
from unittest.mock import patch

from services import gmail_watch


class GmailWatchTests(unittest.TestCase):
    def test_renewal_persists_watch_using_existing_bookmark_safe_helper(self):
        with patch.object(gmail_watch.gmail, "init_service") as init, patch.object(gmail_watch.mailbox_state, "save_watch") as save:
            service = init.return_value
            service.users.return_value.getProfile.return_value.execute.return_value = {
                "emailAddress": "test@example.com"
            }
            service.users.return_value.watch.return_value.execute.return_value = {
                "historyId": "200", "expiration": "1797141142680"
            }
            state = gmail_watch.watch_mailbox()
        save.assert_called_once_with("test@example.com", "200", "1797141142680")
        self.assertIs(state, save.return_value)
