import os
import gc
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.db import init_db, save_profile_to_db, get_profile_from_db
from src.collector import classify_apply_method, collect_and_save_jobs
from src.dashboard import (
    display_name,
    _profile_complete,
    _render_onboarding,
    _render_manual,
    _render_login,
    _render_onboarding_choice
)


class TestOnboardingAndDiscovery(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.db_path = Path(self.temp_dir.name) / "test_app.db"
        init_db(self.db_path)

    def tearDown(self):
        gc.collect()
        try:
            self.temp_dir.cleanup()
        except Exception:
            pass

    def test_profile_complete_true(self):
        profile = {"first_name": "Tufail", "email": "tufail@example.com"}
        self.assertTrue(_profile_complete(profile))

    def test_profile_complete_false(self):
        self.assertFalse(_profile_complete({}))
        self.assertFalse(_profile_complete({"first_name": "Tufail"}))
        self.assertFalse(_profile_complete({"email": "tufail@example.com"}))

    def test_onboarding_saves_to_db(self):
        data = {
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@example.com",
            "phone": "+1234567890",
            "location": "San Francisco, CA",
            "skills": ["Python", "FastAPI"],
            "technologies": ["Docker", "Playwright"],
            "education": "B.S. Computer Science",
            "experience_years": 4,
            "preferred_roles": ["Software Engineer"],
            "preferred_locations": ["Remote"],
            "work_preference": "remote",
            "employment_type": "full-time"
        }
        save_profile_to_db(data, self.db_path)
        loaded = get_profile_from_db(self.db_path)
        self.assertEqual(loaded.get("first_name"), "Jane")
        self.assertEqual(loaded.get("location"), "San Francisco, CA")
        self.assertEqual(loaded.get("skills"), ["Python", "FastAPI"])
        self.assertEqual(loaded.get("experience_years"), 4)
        self.assertEqual(loaded.get("work_preference"), "remote")

    def test_onboarding_preserves_resume_path(self):
        initial = {
            "first_name": "Jane",
            "email": "jane@example.com",
            "resume_path": "config/resume.pdf"
        }
        save_profile_to_db(initial, self.db_path)
        
        # Simulated onboarding update merging existing
        existing = get_profile_from_db(self.db_path)
        updated = dict(existing)
        updated.update({"first_name": "Janet", "location": "New York"})
        save_profile_to_db(updated, self.db_path)

        reloaded = get_profile_from_db(self.db_path)
        self.assertEqual(reloaded.get("resume_path"), "config/resume.pdf")
        self.assertEqual(reloaded.get("first_name"), "Janet")

    def test_classify_apply_method(self):
        self.assertEqual(classify_apply_method("greenhouse"), "auto")
        self.assertEqual(classify_apply_method("lever"), "auto")
        self.assertEqual(classify_apply_method("ashby"), "manual")
        self.assertEqual(classify_apply_method("remotive"), "manual")
        self.assertEqual(classify_apply_method("custom_board"), "manual")

    def test_display_name_slug(self):
        self.assertEqual(display_name("gitlab"), "GitLab")
        self.assertEqual(display_name("spotify"), "Spotify")
        self.assertEqual(display_name("stripe"), "Stripe")
        self.assertEqual(display_name("unknowncorp"), "Unknowncorp")

    def test_job_deduplication_and_fields(self):
        mock_jobs = [
            {
                "id": "gh_1",
                "source": "greenhouse",
                "company": "gitlab",
                "title": "Backend Engineer",
                "url": "https://jobs.example.com/1",
                "description": "Python role",
                "location": "Remote",
                "employment_type": "full-time"
            }
        ]
        with patch("src.collector.fetch_greenhouse_jobs", return_value=mock_jobs), \
             patch("src.collector.fetch_lever_jobs", return_value=[]), \
             patch("src.collector.fetch_ashby_jobs", return_value=[]), \
             patch("src.collector.fetch_remotive_jobs", return_value=[]), \
             patch("src.collector.fetch_external_jobs", return_value=[]):
            
            # First insert
            saved_first = collect_and_save_jobs(companies=["gitlab"], include_remotive=False, db_path=self.db_path)
            self.assertEqual(saved_first, 1)

            # Second insert with identical URL should deduplicate
            saved_second = collect_and_save_jobs(companies=["gitlab"], include_remotive=False, db_path=self.db_path)
            self.assertEqual(saved_second, 0)

            # Verify saved row has apply_method and employment_type
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute("SELECT employment_type, apply_method FROM jobs WHERE url = ?", ("https://jobs.example.com/1",)).fetchone()
                self.assertIsNotNone(row)
                self.assertEqual(row[0], "full-time")
                self.assertEqual(row[1], "auto")

    def test_manual_outcome_update(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO jobs (id, source, company, title, url, apply_method)
                VALUES ('j1', 'ashby', 'testco', 'SWE', 'https://job/1', 'manual')
            """)
            conn.execute("""
                INSERT INTO applications (id, job_id, status)
                VALUES ('app1', 'j1', 'PENDING')
            """)
            conn.execute("""
                UPDATE applications
                SET manual_outcome = 'APPLIED', status = 'APPLIED', updated_at = CURRENT_TIMESTAMP
                WHERE id = 'app1'
            """)
            row = conn.execute("SELECT status, manual_outcome FROM applications WHERE id = 'app1'").fetchone()
            self.assertEqual(row[0], "APPLIED")
            self.assertEqual(row[1], "APPLIED")

    def test_renders_html_without_error(self):
        onboarding_html = _render_onboarding()
        self.assertIn("Candidate Onboarding", onboarding_html)
        self.assertIn("id=\"onboarding-form\"", onboarding_html)
        self.assertIn("id=\"college\"", onboarding_html)
        self.assertIn("id=\"college_location\"", onboarding_html)
        self.assertIn("id=\"no_experience_toggle\"", onboarding_html)
        self.assertIn("id=\"projects-section\"", onboarding_html)
        self.assertIn("id=\"github_url\"", onboarding_html)
        self.assertIn("id=\"linkedin_url\"", onboarding_html)
        self.assertIn("id=\"skills-suggestions\"", onboarding_html)
        self.assertIn("<option value=\"HTML\">", onboarding_html)
        self.assertIn("name=\"work_mode\" value=\"remote\"", onboarding_html)
        self.assertIn("name=\"work_mode\" value=\"hybrid\"", onboarding_html)
        self.assertIn("name=\"work_mode\" value=\"onsite\"", onboarding_html)
        self.assertIn("mode-resume-btn", onboarding_html)
        self.assertIn("mode-manual-btn", onboarding_html)

        manual_html = _render_manual()
        self.assertIn("Manual Applications", manual_html)

    def test_resume_parser_structured_extraction(self):
        from src.resume_parser import parse_resume_text
        sample = """
        John Doe
        john@example.com | +1 555-0199
        linkedin.com/in/johndoe | github.com/johndoe
        Stanford University, Stanford, CA
        B.S. in Computer Science 2024
        Skills: HTML, Python, React, SQL, Docker
        Projects:
        Portfolio Website - Built with HTML and CSS.
        """
        parsed = parse_resume_text(sample)
        self.assertEqual(parsed.get("first_name"), "John")
        self.assertEqual(parsed.get("last_name"), "Doe")
        self.assertEqual(parsed.get("email"), "john@example.com")
        self.assertEqual(parsed.get("college"), "Stanford University")
        self.assertIn("HTML", parsed.get("skills", []))
        self.assertEqual(parsed.get("linkedin_url"), "https://linkedin.com/in/johndoe")
        self.assertEqual(parsed.get("github_url"), "https://github.com/johndoe")


if __name__ == "__main__":
    unittest.main()
