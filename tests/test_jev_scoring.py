import os
import unittest
from unittest.mock import MagicMock, patch
from src.matcher import score_job_with_llm

class TestJevScoring(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "first_name": "Md Tufail",
            "last_name": "Anwar",
            "field_preferences": ["Software Engineering Intern"],
            "resume_text": "Experienced Python and Java developer with AI focus."
        }

    @patch("typesafe_sdk.TypeSafeClient")
    def test_jev_scoring_high_match(self, mock_client_cls):
        # Mock Jev client returning ScoreAnswer with score=8.2
        mock_client = MagicMock()
        mock_ans = MagicMock()
        mock_ans.score = 8.2
        mock_resp = MagicMock()
        mock_resp.answers = {"match_score": mock_ans}
        mock_client.system_one.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        with patch.dict(os.environ, {"JEV_API_KEY": "test_jev_key"}):
            score, cover_letter = score_job_with_llm(
                "Software Engineering Intern",
                "Python backend development",
                self.profile
            )

        self.assertEqual(score, 8)
        self.assertEqual(cover_letter, "")
        mock_client.system_one.assert_called_once()

    @patch("typesafe_sdk.TypeSafeClient")
    def test_jev_scoring_low_match(self, mock_client_cls):
        # Mock Jev client returning ScoreAnswer with score=3.1
        mock_client = MagicMock()
        mock_ans = MagicMock()
        mock_ans.score = 3.1
        mock_resp = MagicMock()
        mock_resp.answers = {"match_score": mock_ans}
        mock_client.system_one.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        with patch.dict(os.environ, {"JEV_API_KEY": "test_jev_key"}):
            score, cover_letter = score_job_with_llm(
                "Chief Financial Officer",
                "Corporate finance oversight",
                self.profile
            )

        self.assertEqual(score, 3)
        self.assertEqual(cover_letter, "")

    def test_heuristic_fallback_when_keys_missing(self):
        # Ensure fallback runs cleanly without keys
        with patch.dict(os.environ, {"JEV_API_KEY": "", "TYPESAFE_API_KEY": "", "GEMINI_API_KEY": ""}, clear=True):
            score, cover_letter = score_job_with_llm(
                "Software Engineering Intern",
                "Backend role",
                self.profile
            )
            self.assertIsInstance(score, int)
            self.assertEqual(score, 8)
            self.assertTrue(len(cover_letter) > 0)

if __name__ == "__main__":
    unittest.main()
