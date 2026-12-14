# Project Requirements Document (PRD)
# Auto Job/Internship Applier — Updated

---

## 1. Overview

**Auto-Job Applier** is a fully automated, single-stack job application tool that:
- Fetches software engineering job postings from public APIs (Greenhouse, Lever, Ashby, Remotive)
- Matches and scores jobs against a candidate's profile using Google Gemini LLM
- Automatically fills and submits application forms using Playwright
- Answers custom application questions using Gemini AI (from profile data only)
- Alerts the user via Telegram when human intervention is required (CAPTCHA, unknown fields)
- Tracks all applications in a dashboard with screenshots and Q&A review
- Retries failed applications automatically before escalating to user

---

## 2. Target Users

- Software engineers, interns, and tech job seekers applying to high volumes of Greenhouse / Lever / Ashby / Remotive postings
- Users wanting to avoid repetitive manual form entry while retaining full control over CAPTCHAs and sensitive data
- Users who want AI-powered custom question answering without hallucination (profile-only answers)

---

## 3. Core Features

### 3.1 Job Collection
- Periodically query public JSON endpoints for:
  - **Greenhouse** — `boards-api.greenhouse.io/v1/boards/{company}/jobs`
  - **Lever** — `api.lever.co/v0/postings/{company}?mode=json`
  - **Ashby** — `api.ashbyhq.com/posting-api/job-board/{company}` *(new)*
  - **Remotive** — `remotive.com/api/remote-jobs?category={field}` *(new)*
- Target companies loaded dynamically from `profile.json` (not hardcoded)
- Deduplicate jobs by URL before adding to queue
- Filter jobs by user's preferred field and location

### 3.2 AI Job Matching & Scoring
- Score each job description against user's resume (0–10) using **Jev** (TypeSafe AI System-One decision model). Jev returns a typed `Score` (0–10) with confidence. Gemini is NOT used for scoring.
- Only queue jobs scoring >= user-defined threshold (default: 6/10)
- Intern-role yes/no gate: Jev also returns a typed `Yes/No` decision on whether the role is an internship before queuing.
- Low-score jobs logged but skipped

### 3.3 Automated Form Filling & Candidate Onboarding
- **Two Entry Modes**:
  - *Auto-Fill through Resume*: Upload PDF resume to parse and automatically pre-populate form fields.
  - *Add Details Manually*: Step-by-step manual form filling.
- **Application Materials & Upload Section**:
  - PDF drag-and-drop / file selector with instant AI text and structured data extraction.
  - Support for deleting / replacing uploaded resumes (for clean testing and iteration).
  - Pre-submission resume PDF upload via Playwright for target job boards.
- **Separated Education & Experience Architecture**:
  - *Education Section*:
    - College / University Name.
    - College Location (City, State / Country).
    - Degree / Field of Study.
    - Graduation / Passing Year.
  - *Professional Experience Section*:
    - Toggle: "I don't have professional experience" (Fresher / Student option).
    - If experienced: Years of experience, job title, and experience summary.
    - If fresher / no experience: Highlights structured **Projects Section** (title, description, tech stack, demo links) to present portfolio work to recruiters.
- **Identity & Web Profiles**:
  - First name, last name, email, phone number, location.
  - GitHub profile / ID and LinkedIn profile / ID prominently featured.
  - Portfolio website URL.
- **Universal Autocomplete Suggestions (<datalist>)**:
  - Live suggestion datalists on form inputs: typing "h" suggests "HTML", "Hibernate", "Haskell"; same for colleges, locations, degrees, roles, technologies.
- **Career Preferences & Work Mode Multi-Select**:
  - Multi-select checkboxes for Work Mode: Remote, Hybrid, On-site (user can select one, multiple, or all).
  - Target roles, target locations, and employment type (Full-time, Internship, Contract, Part-time).
- **Playwright Submission Engine**:
  - Standard field mapping across Greenhouse, Lever, and Ashby.
  - Better Playwright waits for dynamic pages *(done)*.
  - Deterministic screenshot filenames before every submit *(done)*.

### 3.4 Gemini Custom Question Answering *(new)*
*(Gemini's only remaining role.)* Jev handles scoring and intern-role classification. Gemini (`gemini-3.5-flash` via `google-genai` SDK) is used exclusively here for generating free-text answers to custom application questions.
- Detect custom text fields not in standard field mapping
- Send question + user profile to Gemini with strict prompt:
  *"Answer only using the provided profile data. If information is not available, return UNKNOWN."*
- Temperature: 0.3, max tokens: 200
- If Gemini returns `UNKNOWN` → mark application `PENDING` with reason `UNKNOWN_FIELD`
- Log question + answer for dashboard review

### 3.5 Human Checkpoint (PENDING State)
- Automatically detect and pause on:
  - **CAPTCHA** — reCAPTCHA / hCaptcha iframe detected
  - **Unknown field** — required field not in profile, Gemini returns UNKNOWN
  - **Form error** — unexpected page structure or missing submit button
- On PENDING: save screenshot, send Telegram alert with reason
- Dashboard shows exact reason per pending item with "Open Job URL" and "Skip" buttons

### 3.6 Application Failure & Retry Handling *(new)*
- Track failed applications separately with `retry_count` field
- Auto-retry FAILED applications once after 1 hour
- Maximum 2 retry attempts per application
- After 2 failures → mark `PERMANENT_FAIL`, send Telegram notification
- All failure reasons logged to `logs/failures.log`
- Dashboard shows retry count and last error message per application

### 3.7 Dashboard (Web UI)
- Single-file dashboard showing all application statuses
- **Status summary** at top: Applied 🟢 / Pending 🟡 / Failed 🔴 / Total counts
- **Filter tabs**: All / Applied / Pending / Failed
- **Screenshots tab**: view screenshot per application *(new)*
- **Custom Q&A review**: see question asked + Gemini answer given *(new)*
- **Pending cards**: exact reason + "Open Job URL" + "Skip" + "Retry" buttons *(new)*
- **Authentication**: login required to access dashboard *(new)*

### 3.8 Notifications (Telegram)
- Immediate alert when application goes PENDING (with reason)
- Daily summary at 8 PM: Applied / Pending / Failed counts *(done)*
- Alert on PERMANENT_FAIL after 2 retries *(new)*

### 3.9 Rate Limiting & Safety
- Daily application cap: default 20 applications/24h *(done)*
- Per-user configurable limit
- App stops queuing once daily limit reached
- 3–5 second delay between form field fills
- Never bypass or solve CAPTCHAs programmatically

---

## 4. Security Requirements *(new)*

- All secrets (API keys, Telegram token, email credentials) stored in `.env` only — never in `profile.json`
- `.env` added to `.gitignore`; `.env.example` committed with empty values
- Resume PDF encrypted at rest (AES or S3 server-side encryption)
- Dashboard and all API routes protected with JWT authentication
- Profile data and resume content never logged to console or log files
- Passwords hashed with BCrypt

---

## 5. Non-Functional Requirements

| Requirement | Detail |
|---|---|
| **Reliability** | Failed jobs auto-retried once after 1 hour |
| **Safety** | Max 20–30 applications per day, screenshots before every submit |
| **Privacy** | Profile data used only for applying, never shared or logged |
| **Legal** | Only Greenhouse / Lever / Ashby / Remotive public APIs — no LinkedIn/Indeed scraping |
| **LLM Honesty** | Gemini answers only from profile; returns UNKNOWN rather than hallucinating |
| **Scalability** | Designed for single user now, multi-user later |

---

## 6. Testing Requirements *(new)*

- Unit tests for `llm_service.py` (mock Gemini, test score + answer functions)
- Unit tests for each collector (mock API response, verify job parsing)
- Integration test: full collect → score → apply dry-run flow
- CAPTCHA detection test: verify PENDING returned on reCAPTCHA page
- UNKNOWN_FIELD test: field not in profile → verify PENDING returned
- Daily limit test: verify app stops after 20 applications
- Retry logic test: force failure → verify retry fires after 1 hour
- All tests in `/tests` folder using `pytest`

---

## 7. Deployment
This is a single-stack local application. No cloud deployment is planned for v1.
- Runtime: Python 3.10+, SQLite (`app.db`), Playwright, FastAPI (`src/dashboard.py`), Telegram Bot.
- All secrets in `.env` (never committed).
- First live test uses `daily_apply_limit: 5` for monitoring.

---

## 8. Out of Scope (v1)

- Mobile app
- Browser extension
- LinkedIn / Indeed / Naukri automation (ToS violation)
- Interview scheduling
- Application response / email tracking
- Payment / subscription system
- Multi-user support

---

## 9. Current Status

| Phase | Tasks | Status |
|---|---|---|
| Core automation | 1–12 | ✅ Done |
| Gemini Q&A + collectors | 13–15 | ✅ Done |
| Dashboard & retry handling | 16–17 | ✅ Done |
| Security + auth | 18–19 | ✅ Done |
| Test suite | 20 | ✅ Done |
| Docker & deployment | 21 | ✅ Done |
| SDK modernization & board fix | 22–24 | ✅ Done |
| UI overhaul & AI flight deck | 25–29 | ✅ Done |
| Discovery & manual tracking | 30 | ✅ Done |
| Profile & Onboarding Upgrade | 31 | ✅ Done |
| Document & pre-live fixes | 32–36 | 🔲 Planned |
| Jev integration | 37–39 | 🔲 Planned |

**Tasks 1–31 Complete & Verified. Tasks 32–39 Planned.**

---

## 10. Success Metrics

- 5 jobs per day (first live run limit); scale after audit.
- Less than 5% failure rate on Greenhouse / Lever / Ashby forms
- Pending rate under 15% of total applications
- Custom questions answered correctly from profile > 80% of the time
- User spends less than 5 minutes/day resolving pending items