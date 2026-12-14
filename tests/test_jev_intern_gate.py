import os
import unittest
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.matcher import is_internship_role, process_unscored_jobs
from src.db import init_db, save_profile_to_db

class TestJevInternGate(unittest.TestCase):
    def setUp(self):
        self.profile_intern = {
            "first_name": "Md Tufail",
            "last_name": "Anwar",
            "employment_type": "internship",
            "preferred_roles": ["Software Engineering Intern"],
            "resume_text": "Python developer and AI student."
        }
        self.profile_fulltime = {
            "first_name": "Md Tufail",
            "last_name": "Anwar",
            "employment_type": "full-time",
            "preferred_roles": ["Software Engineer"],
            "resume_text": "Experienced full time developer."
        }

    @patch("typesafe_sdk.TypeSafeClient")
    def test_jev_noul_true_for_intern_role(self, mock_client_cls):
        mock_client = MagicMock()
        mock_ans = MagicMock()
        mock_ans.noul = True
        mock_resp = MagicMock()
        mock_resp.answers = {"is_intern": mock_ans}
        mock_client.system_one.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        with patch.dict(os.environ, {"JEV_API_KEY": "test_jev_key"}):
            result = is_internship_role(
                "Software Engineering Intern",
                "Summer 2027 internship program for students",
                self.profile_intern
            )
        self.assertTrue(result)
        mock_client.system_one.assert_called_once()

    @patch("typesafe_sdk.TypeSafeClient")
    def test_jev_noul_false_for_senior_role(self, mock_client_cls):
        mock_client = MagicMock()
        mock_ans = MagicMock()
        mock_ans.noul = False
        mock_resp = MagicMock()
        mock_resp.answers = {"is_intern": mock_ans}
        mock_client.system_one.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        with patch.dict(os.environ, {"JEV_API_KEY": "test_jev_key"}):
            result = is_internship_role(
                "Principal Distributed Systems Architect",
                "15+ years experience required leading engineering orgs",
                self.profile_intern
            )
        self.assertFalse(result)

    def test_passthrough_when_not_internship_mode(self):
        # Even if role is Senior, if user seeks full-time, gate passes through
        result = is_internship_role(
            "Principal Distributed Systems Architect",
            "15+ years experience required",
            self.profile_fulltime
        )
        self.assertTrue(result)

    def test_keyword_fallback_when_keys_missing(self):
        with patch.dict(os.environ, {"JEV_API_KEY": "", "TYPESAFE_API_KEY": ""}, clear=True):
            self.assertTrue(is_internship_role("Backend Intern", "Join our team", self.profile_intern))
            self.assertFalse(is_internship_role("Senior Director of Engineering", "Lead orgs", self.profile_intern))

    def test_keyword_fallback_rejects_internal_titles(self):
        with patch.dict(os.environ, {"JEV_API_KEY": "", "TYPESAFE_API_KEY": ""}, clear=True):
            self.assertFalse(is_internship_role("Lead Internal Events & Production Strategist", "Internal events lead", self.profile_intern))
            self.assertFalse(is_internship_role("International Business Specialist", "Global accounts", self.profile_intern))
            self.assertTrue(is_internship_role("Software Engineering Intern", "Student internship", self.profile_intern))
            self.assertTrue(is_internship_role("Engineering Co-op", "Co-op student", self.profile_intern))

    def test_process_unscored_jobs_skips_non_intern(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            init_db(db_path)
            save_profile_to_db(self.profile_intern, db_path)

            conn = sqlite3.connect(db_path)
            conn.execute("""
                INSERT INTO jobs (id, source, company, title, url, description)
                VALUES ('job_senior_1', 'greenhouse', 'TestCorp', 'Senior VP of Engineering', 'https://job/1', 'Manage executive directors.')
            """)
            conn.commit()
            conn.close()

            with patch("src.matcher.is_internship_role", return_value=False):
                count = process_unscored_jobs(db_path)

            self.assertEqual(count, 0)
            conn = sqlite3.connect(db_path)
            row = conn.execute("SELECT status, score FROM applications WHERE job_id = 'job_senior_1'").fetchone()
            conn.close()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "SKIPPED_NOT_INTERN")
            self.assertEqual(row[1], 0)

if __name__ == "__main__":
    unittest.main()
