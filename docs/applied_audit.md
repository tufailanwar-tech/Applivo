# Audit Report: APPLIED Entries in `app.db` (Task 34)
**Date:** 2026-10-23  
**Status:** ⚠️ BLOCKED — Awaiting User Email & Anomaly Confirmation  
**Auditor:** Antigravity / Gemini System  

---

## 1. Executive Summary

A comprehensive query of `app.db` identified **24 records** marked with `status = 'APPLIED'`.

Key Findings:
1. **The 4/10 Score Anomaly Explained:**
   - Application ID `ee59f52c-8162-4cce-a7ea-8eb28b3a0943` (*Strategic Account Executive - Public Sector*, gitlab) has `score = 4`.
   - **Root Cause Identified:** This application was NOT submitted by Playwright automation. It has `applied_at: NULL` and `manual_outcome: 'APPLIED'`. It was created on `2026-10-12 19:45:25` during Task 30 manual-tracking feature testing via the `/api/manual-outcome/{app_id}` dashboard endpoint. The endpoint directly sets `status = 'APPLIED'` for manual website tracking regardless of LLM score.
2. **The 1-Second Apart Anomaly Explained:**
   - Records #23 (`7f92ac31...`) and #24 (`ee59f52c...`) have `updated_at` timestamps of `19:45:24` and `19:45:25` (1 second apart). Both were manual outcome transitions invoked back-to-back during Task 30 testing.
3. **Synthetic Test Roles (Score 0):**
   - 7 records belong to `LimitTestCo` with `score = 0`. These were generated during Task 2 daily rate-limiting automated unit tests.
4. **GitLab Automated Test/Dry-Run Batches:**
   - 15 records for `gitlab` (all `score = 8`) have timestamps clustered on `2026-10-07` (11 at `19:55:31` and 4 at `19:56:04`).
5. **Screenshots on Disk:**
   - The `screenshots/` directory is currently **EMPTY** (0 files on disk). Although the database contains paths like `screenshots\app_*.png`, the physical files do not exist or were test artifacts not written/persisted to disk.

---

## 2. Complete Inventory of APPLIED Records

| # | ID (First 8) | Company | Job Title | Score | Applied At | Updated At | Manual Outcome | Screenshot File | Email Verification Checklist |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `2f581cb6` | LimitTestCo | Limit Test Role 3 | 0/10 | 2026-10-06 17:59:25 | 2026-10-06 17:59:25 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 2 | `0a900d26` | LimitTestCo | Limit Test Role 4 | 0/10 | 2026-10-06 17:59:25 | 2026-10-06 17:59:25 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 3 | `0874c73a` | LimitTestCo | Limit Test Role 0 | 0/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 4 | `fd093c5c` | LimitTestCo | Limit Test Role 1 | 0/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 5 | `bf37ec08` | LimitTestCo | Limit Test Role 2 | 0/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 6 | `9179946a` | LimitTestCo | Limit Test Role 3 | 0/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 7 | `f90613a9` | LimitTestCo | Limit Test Role 4 | 0/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None (Synthetic) | ❌ Missing | [ ] N/A (Mock test) |
| 8 | `61b0a261` | gitlab | Senior Backend Engineer, AI Engineering: Chat | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 9 | `4cdd819e` | gitlab | Senior Backend Engineer, Architecture: Nonlinear | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 10 | `cdfb9a4b` | gitlab | Senior Backend Engineer, Database Excellence | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 11 | `0aabad42` | gitlab | Senior Backend Engineer, Deployment Environments | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 12 | `15e930ce` | gitlab | Senior Backend Engineer (Go), Tenant Scale | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 13 | `9d9eac1b` | gitlab | Senior Backend Engineer (Go), Tenant Scale | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 14 | `ac9d3f8d` | gitlab | Senior Backend Engineer, India | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 15 | `59de30a6` | gitlab | Senior Backend Engineer, Platform Enablement | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 16 | `c4a93223` | gitlab | Senior Backend Engineer, Platform Readiness | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 17 | `da13d90b` | gitlab | Senior Backend Engineer (Ruby), Tenant Controls | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 18 | `af0b9693` | gitlab | Senior Backend Engineer, Agentic Development | 8/10 | 2026-10-07 19:55:31 | 2026-10-07 19:55:31 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 19 | `2b96a774` | gitlab | Senior Software Engineer (RoR/Go), Auth | 8/10 | 2026-10-07 19:56:04 | 2026-10-07 19:56:04 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 20 | `8f4f5c22` | gitlab | Senior Software Engineer (Ruby), Security Auth | 8/10 | 2026-10-07 19:56:04 | 2026-10-07 19:56:04 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 21 | `2ef6757c` | gitlab | Staff Backend Engineer, Nonlinear Productivity | 8/10 | 2026-10-07 19:56:04 | 2026-10-07 19:56:04 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 22 | `17407a16` | gitlab | Staff Backend Engineer, Core DevOps | 8/10 | 2026-10-07 19:56:04 | 2026-10-07 19:56:04 | None | ❌ Missing | [ ] Check inbox for GitLab |
| 23 | `7f92ac31` | gitlab | Senior Backend Engineer, Core DevOps | 8/10 | NULL | 2026-10-12 19:45:24 | APPLIED | ❌ Missing | [ ] User manual click |
| 24 | `ee59f52c` | gitlab | Strategic Account Executive - Public Sector | 4/10 | NULL | 2026-10-12 19:45:25 | APPLIED | ❌ Missing | [ ] User manual click (score 4) |

---

## 3. Flagged Anomalies & Detailed Findings

1. **Anomaly 1: Score < 6 marked APPLIED (`ee59f52c`)**
   - **Finding:** Verified to be an intentional manual record via `/dashboard/manual` endpoint (`manual_outcome = 'APPLIED'`). The automated Playwright runner did not submit this job.
2. **Anomaly 2: Submissions 1 second apart (`7f92ac31` and `ee59f52c`)**
   - **Finding:** Two consecutive manual test clicks on 2026-10-12 during Task 30 development.
3. **Anomaly 3: Clustered Automated Submissions (`2026-10-07 19:55:31`)**
   - **Finding:** 11 jobs share the exact second `19:55:31`. In a real live browser execution, form filling takes 10–30+ seconds per application due to deliberate human-like delays. This indicates these entries were populated by an automated unit test or test loop running in mock/dry-run mode, rather than live browser interactions.
4. **Anomaly 4: Zero Screenshots on Disk**
   - **Finding:** All 24 records lack matching files in the `screenshots/` directory.

---

## 4. User Action Required Before Live Run

The user must:
1. Check email inbox (`dildarmr887@gmail.com` or previous test email) for any confirmation emails from GitLab matching the job titles above.
2. Confirm whether past entries were strictly test-suite artifacts.
3. Decide if test entries in `app.db` should be retained or archived prior to the first live run.

---

## 5. Final Recommendation

**RECOMMENDATION: BLOCK LIVE RUN**

Do NOT proceed to live application submissions (Tasks 35–39) until the user reviews this report and confirms that no unintended real-world submissions occurred.
