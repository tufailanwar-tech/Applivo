import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from src.db import init_db, save_profile_to_db, get_profile_from_db

class TestDatabase(unittest.TestCase):

    def test_init_db_idempotent(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
            test_db = Path(tmp_dir) / "test_schema.db"
            
            # Initial run
            init_db(test_db)
            self.assertTrue(test_db.exists())

            # Second run on existing DB — must not raise OperationalError or duplicate column errors
            init_db(test_db)

            conn = sqlite3.connect(test_db)
            try:
                tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                self.assertIn("jobs", tables)
                self.assertIn("applications", tables)
                self.assertIn("profile", tables)

                job_cols = [c[1] for c in conn.execute("PRAGMA table_info(jobs)").fetchall()]
                self.assertIn("employment_type", job_cols)
                self.assertIn("apply_method", job_cols)

                app_cols = [c[1] for c in conn.execute("PRAGMA table_info(applications)").fetchall()]
                self.assertIn("retry_count", app_cols)
                self.assertIn("last_error", app_cols)
                self.assertIn("manual_outcome", app_cols)
            finally:
                conn.close()

    def test_profile_db_roundtrip(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
            test_db = Path(tmp_dir) / "test_profile.db"
            init_db(test_db)

            sample_data = {
                "first_name": "Tufail",
                "email": "test@example.com",
                "target_companies": ["stripe", "palantir"]
            }
            save_profile_to_db(sample_data, db_path=test_db)
            loaded = get_profile_from_db(db_path=test_db)
            self.assertEqual(loaded.get("first_name"), "Tufail")
            self.assertEqual(loaded.get("email"), "test@example.com")
            self.assertEqual(loaded.get("target_companies"), ["stripe", "palantir"])

if __name__ == "__main__":
    unittest.main()
