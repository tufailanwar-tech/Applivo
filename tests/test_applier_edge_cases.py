import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.applier import apply_to_job, _get_base_domain

class TestApplierEdgeCases(unittest.TestCase):

    def setUp(self):
        self.profile = {
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "phone": "+1234567890",
            "resume_path": ""
        }

    def test_base_domain_helper(self):
        self.assertEqual(_get_base_domain("https://boards.greenhouse.io/stripe/jobs/1"), "greenhouse.io")
        self.assertEqual(_get_base_domain("https://www.linkedin.com/jobs/view/123"), "linkedin.com")
        self.assertEqual(_get_base_domain("https://jobs.ashbyhq.com/ramp/abc"), "ashbyhq.com")

    def test_manual_apply_gate(self):
        status, reason, ss_path = apply_to_job(
            job_url="https://example.com/job/1",
            profile=self.profile,
            dry_run=False,
            apply_method="manual"
        )
        self.assertEqual(status, "PENDING")
        self.assertEqual(reason, "MANUAL_APPLY_REQUIRED")

    @patch("playwright.sync_api.sync_playwright")
    def test_external_redirect_detected(self, mock_playwright):
        mock_p = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_playwright.return_value.__enter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page

        # Simulated redirect: Greenhouse link redirects to external LinkedIn
        mock_page.url = "https://www.linkedin.com/jobs/view/999"

        status, reason, _ = apply_to_job(
            job_url="https://boards.greenhouse.io/company/jobs/123",
            profile=self.profile,
            dry_run=False
        )
        self.assertEqual(status, "PENDING")
        self.assertEqual(reason, "REDIRECT_DETECTED")
        mock_page.screenshot.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_file_input_accept_guard_rejects_non_pdf(self, mock_playwright):
        mock_p = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_playwright.return_value.__enter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page

        mock_page.url = "https://boards.greenhouse.io/company/jobs/123"
        mock_page.query_selector.side_effect = lambda sel: (
            mock_file_el if "input[type='file']" in sel else None
        )
        mock_file_el = MagicMock()
        mock_file_el.get_attribute.return_value = ".docx,.doc"

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            pdf_path = f.name

        try:
            profile_with_pdf = dict(self.profile, resume_path=pdf_path)
            status, reason, _ = apply_to_job(
                job_url="https://boards.greenhouse.io/company/jobs/123",
                profile=profile_with_pdf,
                dry_run=False
            )
            self.assertEqual(status, "PENDING")
            self.assertEqual(reason, "RESUME_FORMAT_REJECTED")
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)

    @patch("playwright.sync_api.sync_playwright")
    def test_expanded_submit_selector_ashby_data_testid(self, mock_playwright):
        mock_p = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_playwright.return_value.__enter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page

        mock_page.url = "https://jobs.ashbyhq.com/ramp/jobs/123"
        mock_btn = MagicMock()

        def query_selector_mock(selector):
            if "button[data-testid='submit-application-button']" in selector:
                return mock_btn
            return None

        mock_page.query_selector.side_effect = query_selector_mock
        mock_page.query_selector_all.return_value = []

        status, reason, _ = apply_to_job(
            job_url="https://jobs.ashbyhq.com/ramp/jobs/123",
            profile=self.profile,
            dry_run=False
        )
        self.assertEqual(status, "APPLIED")
        self.assertEqual(reason, "")
        mock_btn.click.assert_called_once()

    @patch("playwright.sync_api.sync_playwright")
    def test_submit_button_not_found(self, mock_playwright):
        mock_p = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_playwright.return_value.__enter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page

        mock_page.url = "https://boards.greenhouse.io/company/jobs/123"
        mock_page.query_selector.return_value = None
        mock_page.query_selector_all.return_value = []

        status, reason, _ = apply_to_job(
            job_url="https://boards.greenhouse.io/company/jobs/123",
            profile=self.profile,
            dry_run=False
        )
        self.assertEqual(status, "PENDING")
        self.assertEqual(reason, "SUBMIT_BUTTON_NOT_FOUND")

    @patch("playwright.sync_api.sync_playwright")
    def test_phone_fill_relocates_on_detached_element(self, mock_playwright):
        mock_p = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_playwright.return_value.__enter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page

        stale_phone = MagicMock()
        stale_phone.fill.side_effect = Exception("ElementHandle.fill: Element is not attached to the DOM")
        fresh_phone = MagicMock()
        submit_btn = MagicMock()

        def qs(sel):
            if "phone" in sel:
                return stale_phone
            if "submit" in sel:
                return submit_btn
            return None

        mock_page.url = "https://job-boards.greenhouse.io/twitch/jobs/123"
        mock_page.query_selector.side_effect = qs
        mock_page.wait_for_selector.return_value = fresh_phone
        mock_page.query_selector_all.return_value = []

        status, reason, _ = apply_to_job(
            job_url="https://job-boards.greenhouse.io/twitch/jobs/123",
            profile={**self.profile, "phone": "8873288745"},
            dry_run=False
        )
        self.assertEqual(status, "APPLIED")
        fresh_phone.fill.assert_called_once_with("8873288745")

if __name__ == "__main__":
    unittest.main()
