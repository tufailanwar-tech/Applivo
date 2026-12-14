import os
import unittest
from unittest.mock import patch, MagicMock
from src.notifier import send_telegram_message, notify_pending_job

class TestNotifier(unittest.TestCase):

    def test_send_telegram_missing_credentials(self):
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "", "TELEGRAM_CHAT_ID": ""}):
            result = send_telegram_message("Test message", bot_token=None, chat_id=None)
            self.assertFalse(result)

    @patch("urllib.request.urlopen")
    def test_send_telegram_success(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        result = send_telegram_message("Hello", bot_token="123:test", chat_id="999")
        self.assertTrue(result)
        self.assertEqual(mock_urlopen.call_count, 1)

    @patch("urllib.request.urlopen")
    def test_send_telegram_http_error(self, mock_urlopen):
        mock_urlopen.side_effect = Exception("HTTP 401 Unauthorized")

        result = send_telegram_message("Hello", bot_token="123:bad", chat_id="999")
        self.assertFalse(result)

    @patch("src.notifier.send_telegram_message")
    def test_notify_pending_job_formatting(self, mock_send):
        mock_send.return_value = True
        result = notify_pending_job("Acme Inc", "Software Engineer", "CAPTCHA_DETECTED", "https://acme.com/job")
        self.assertTrue(result)
        mock_send.assert_called_once()
        sent_msg = mock_send.call_args[0][0]
        self.assertIn("Acme Inc", sent_msg)
        self.assertIn("Software Engineer", sent_msg)
        self.assertIn("CAPTCHA_DETECTED", sent_msg)
        self.assertIn("https://acme.com/job", sent_msg)

if __name__ == "__main__":
    unittest.main()
