import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import main
from src.db import init_db, save_profile_to_db
from src.applier import PHONE_REQUIRED_REASON, apply_to_job, process_queued_applications
from src.matcher import process_unscored_jobs

class TestPipeline(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db_path = Path(self.temp_dir.name) / "test_app.db"
        init_db(self.db_path)
        self.profile = {
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@example.com",
            "phone": "+1234567890",
            "daily_apply_limit": 2,
            "field_preferences": ["Engineer"]
        }
        save_profile_to_db(self.profile, self.db_path)

    def tearDown(self):
        import gc
        gc.collect()
        try:
            self.temp_dir.cleanup()
        except Exception:
            pass

    def test_daily_apply_limit_enforced(self):
        # Insert 3 jobs
        with sqlite3.connect(self.db_path) as conn:
            for i in range(3):
                conn.execute("INSERT INTO jobs (id, source, company, title, url) VALUES (?, ?, ?, ?, ?)",
                             (f"job_{i}", "lever", "testco", f"Title {i}", f"https://job/{i}"))
                conn.execute("INSERT INTO applications (id, job_id, status, score) VALUES (?, ?, 'QUEUED', 8)",
                             (f"app_{i}", f"job_{i}"))

        # Daily limit is 2
        processed = process_queued_applications(self.db_path, dry_run=True)
        self.assertEqual(processed, 2)

        # Remaining processed on next run should be 0 because daily limit reached
        processed_next = process_queued_applications(self.db_path, dry_run=True)
        self.assertEqual(processed_next, 0)

    def test_failed_application_retries_and_permanent_fail(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO jobs (id, source, company, title, url) VALUES (?, ?, ?, ?, ?)",
                         ("job_err", "lever", "testco", "Title Err", "https://job/err"))
            conn.execute("INSERT INTO applications (id, job_id, status, retry_count) VALUES (?, ?, 'FAILED', 1)",
                         ("app_err", "job_err"))

        with patch("src.applier.apply_to_job", return_value=("FAILED", "Simulated Error", "screenshot.png")):
            process_queued_applications(self.db_path, dry_run=False)

        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT status, retry_count FROM applications WHERE id = 'app_err'").fetchone()
            self.assertEqual(row[0], "PERMANENT_FAIL")
            self.assertEqual(row[1], 2)

    def test_live_preflight_warns_for_phone_but_blocks_invalid_settings(self):
        resume_path = self.db_path.with_suffix(".pdf")
        resume_path.write_bytes(b"%PDF-1.7")
        profile = dict(
            self.profile, phone="123456", employment_type="internship", daily_apply_limit=5,
            github_url="https://github.com/jane", linkedin_url="https://www.linkedin.com/in/jane",
            resume_path=str(resume_path), resume_text="Candidate resume",
            preferred_roles=["Software Engineer Intern"], field_preferences=["Software Internship"],
        )
        live_env = {
            "GEMINI_API_KEY": "test", "TYPESAFE_API_KEY": "test",
            "TELEGRAM_BOT_TOKEN": "test", "TELEGRAM_CHAT_ID": "test",
        }
        with patch.dict(os.environ, live_env, clear=True), patch.object(main, "send_telegram_message") as alert:
            with patch("builtins.print") as log:
                main.check_live_preflight(profile)
            alert.assert_called_once()
            self.assertIn("10-digit", alert.call_args.args[0])
            log.assert_called_once_with(alert.call_args.args[0])

            alert.reset_mock()
            main.check_live_preflight(dict(profile, phone="(555) 123-4567"))
            alert.assert_not_called()

            invalid_settings = {
                "employment_type": "full-time", "daily_apply_limit": 6,
                "preferred_roles": ["Internal Tools"], "field_preferences": ["Engineer"],
            }
            for key, value in invalid_settings.items():
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                    main.check_live_preflight(dict(profile, **{key: value}))

            del os.environ["TELEGRAM_CHAT_ID"]
            with patch.object(main, "load_profile_json", return_value=profile), patch.object(main, "init_db") as init:
                with self.assertRaisesRegex(ValueError, "TELEGRAM_CHAT_ID"):
                    main.run_pipeline(dry_run=False)
                init.assert_not_called()

    @patch("src.applier.notify_pending_job")
    @patch("playwright.sync_api.sync_playwright")
    def test_required_phone_checkpoint_allows_next_application_at_limit(self, playwright, notify):
        save_profile_to_db(dict(self.profile, phone="123456", daily_apply_limit=1), self.db_path)
        required_page, optional_page = MagicMock(), MagicMock()
        browser = playwright.return_value.__enter__.return_value.chromium.launch.return_value
        browser.new_page.side_effect = [required_page, optional_page]
        page_urls = ("https://example.com/required", "https://example.com/optional")
        for i, (page, url) in enumerate(zip((required_page, optional_page), page_urls)):
            page.url = url
            page.query_selector_all.return_value = []
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("INSERT INTO jobs (id, source, company, title, url) VALUES (?, 'lever', 'Testco', ?, ?)",
                             (str(i), f"Internship {i}", url))
                conn.execute("INSERT INTO applications (id, job_id, status) VALUES (?, ?, 'QUEUED')", (str(i), str(i)))
        phone, submit = MagicMock(), MagicMock()
        required_page.query_selector.side_effect = lambda selector: (
            phone if ":required" in selector else submit if "#submit_app" in selector else None
        )
        optional_page.query_selector.side_effect = lambda selector: submit if "#submit_app" in selector else None

        self.assertEqual(process_queued_applications(self.db_path, dry_run=False), 2)
        with sqlite3.connect(self.db_path) as conn:
            self.assertEqual(conn.execute(
                "SELECT status, pending_reason FROM applications ORDER BY id"
            ).fetchall(), [("PENDING", PHONE_REQUIRED_REASON), ("APPLIED", "")])
        notify.assert_called_once_with(
            company="Testco", job_title="Internship 0", reason=PHONE_REQUIRED_REASON, job_url=page_urls[0],
        )
        submit.click.assert_called_once()

if __name__ == "__main__":
    unittest.main()
