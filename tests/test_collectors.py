import unittest
import tempfile
import sqlite3
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.db import init_db
from src.collector import (
    fetch_greenhouse_jobs,
    fetch_lever_jobs,
    fetch_ashby_jobs,
    fetch_remotive_jobs,
    collect_and_save_jobs,
)

class TestCollectors(unittest.TestCase):

    @patch("urllib.request.urlopen")
    def test_fetch_greenhouse_jobs(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b'{"jobs": [{"id": 101, "title": "Dev", "absolute_url": "https://gh/101", "content": "Desc", "location": {"name": "Remote"}}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        jobs = fetch_greenhouse_jobs("testco")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "gh_101")
        self.assertEqual(jobs[0]["title"], "Dev")

    @patch("urllib.request.urlopen")
    def test_fetch_lever_jobs(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b'[{"id": "lev_202", "text": "Backend Eng", "hostedUrl": "https://lever/202", "descriptionPlain": "Desc", "categories": {"location": "Remote"}}]'
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        jobs = fetch_lever_jobs("testco")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "lever_lev_202")

    @patch("urllib.request.urlopen")
    def test_fetch_ashby_jobs(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b'{"jobs": [{"id": "ash_303", "title": "Full Stack", "jobUrl": "https://ashby/303", "descriptionPlain": "Desc", "location": "Remote"}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        jobs = fetch_ashby_jobs("testco")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "ashby_ash_303")

    @patch("urllib.request.urlopen")
    def test_fetch_remotive_jobs(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b'{"jobs": [{"id": 404, "title": "Python Dev", "company_name": "Acme", "url": "https://remotive/404", "description": "Desc", "candidate_required_location": "Remote"}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        jobs = fetch_remotive_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "remotive_404")

    @patch("src.collector.fetch_greenhouse_jobs")
    def test_collect_and_save_jobs_dedup(self, mock_fetch_gh):
        mock_fetch_gh.return_value = [
            {"id": "gh_1", "source": "greenhouse", "company": "stripe", "title": "Dev 1", "url": "https://stripe.com/job/1", "description": "", "location": "Remote"},
            {"id": "gh_2", "source": "greenhouse", "company": "stripe", "title": "Dev 2 (Dup URL)", "url": "https://stripe.com/job/1", "description": "", "location": "Remote"}
        ]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
            test_db = Path(tmp_dir) / "test_dedup.db"
            init_db(test_db)
            saved = collect_and_save_jobs(["stripe"], include_remotive=False, db_path=test_db)
            self.assertEqual(saved, 1)

            conn = sqlite3.connect(test_db)
            try:
                count = conn.execute("SELECT COUNT(*) FROM jobs WHERE url = 'https://stripe.com/job/1'").fetchone()[0]
                self.assertEqual(count, 1)
            finally:
                conn.close()

    @patch("src.collector.fetch_greenhouse_jobs")
    @patch("src.collector.fetch_lever_jobs")
    @patch("src.collector.fetch_ashby_jobs")
    def test_unknown_company_skips_gracefully(self, mock_ashby, mock_lever, mock_gh):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
            test_db = Path(tmp_dir) / "test_unknown.db"
            init_db(test_db)
            saved = collect_and_save_jobs(["non_existent_corp_xyz"], include_remotive=False, db_path=test_db)
            self.assertEqual(saved, 0)
            mock_gh.assert_not_called()
            mock_lever.assert_not_called()
            mock_ashby.assert_not_called()

if __name__ == "__main__":
    unittest.main()

