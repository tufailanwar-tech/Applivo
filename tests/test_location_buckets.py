import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from collector import classify_location_bucket
from db import init_db, save_profile_to_db
from matcher import process_unscored_jobs


class TestLocationBuckets(unittest.TestCase):
    def test_classify_location_bucket(self):
        self.assertEqual(classify_location_bucket("Bengaluru"), "india")
        self.assertEqual(classify_location_bucket("Bangalore, India"), "india")
        self.assertEqual(classify_location_bucket("Remote, India"), "india")
        self.assertEqual(classify_location_bucket("Hyderabad, Telangana, India"), "india")
        self.assertEqual(classify_location_bucket("Remote"), "remote")
        self.assertEqual(classify_location_bucket("Anywhere"), "remote")
        self.assertEqual(classify_location_bucket("Remote - Worldwide"), "remote")
        self.assertEqual(classify_location_bucket("Remote, US"), "outside_india")
        self.assertEqual(classify_location_bucket("San Francisco, CA, US; Remote, US"), "outside_india")
        self.assertEqual(classify_location_bucket("Foster City, CA"), "outside_india")
        self.assertEqual(classify_location_bucket(""), "outside_india")

    def test_outside_india_never_promoted_to_queued(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            init_db(db_path)
            save_profile_to_db({
                "employment_type": "internship",
                "location_buckets": ["india", "remote"],
                "resume_text": "Python Developer",
            }, db_path=db_path)

            import gc
            import sqlite3
            conn = sqlite3.connect(db_path)
            try:
                conn.executemany(
                    "INSERT INTO jobs (id, source, company, title, url, description, location, location_bucket) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [
                        ("j1", "greenhouse", "stripe", "Software Engineer Intern", "https://ex.com/1", "Python", "Bengaluru", "india"),
                        ("j2", "greenhouse", "replit", "Software Engineer Intern", "https://ex.com/2", "Python", "Foster City, CA", "outside_india"),
                        ("j3", "greenhouse", "acme", "Backend Intern", "https://ex.com/3", "Python", "Remote", "remote"),
                    ],
                )
                conn.commit()
            finally:
                conn.close()

            with patch("matcher.is_internship_role", return_value=True), \
                 patch("matcher.score_job_with_llm", return_value=(8, "")):
                scored = process_unscored_jobs(db_path=db_path, min_score=6)

            self.assertEqual(scored, 3)
            conn = sqlite3.connect(db_path)
            try:
                statuses = dict(conn.execute("SELECT job_id, status FROM applications").fetchall())
            finally:
                conn.close()
            gc.collect()
            self.assertEqual(statuses["j1"], "QUEUED")
            self.assertEqual(statuses["j2"], "SCORED")
            self.assertEqual(statuses["j3"], "QUEUED")


if __name__ == "__main__":
    unittest.main()
