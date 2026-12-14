# Applivo UI/UX Comprehensive Audit Report

**Audit Date:** 2026-10-23  
**Audited Scope:** All 9 frontend pages of the Applivo Dashboard & Web Application  
**Artifacts Generated:** Screenshots captured in `docs/ui_audit/`  
**Design Standard Reference:** Plus Jakarta Sans typography, SaaS Flat Design System, `#0369A1` Primary, `#E85D24` Accent, `#F6F0E7` Warm Neutral Background, Vector-only icons (no emojis).

---

## Executive Summary

The backend pipeline (Tasks 46–52) is fully functional and stable with 3,890+ jobs, verified scoring, and zero live application risk. However, the frontend currently displays severe visual inconsistency, missing layout sections, unstyled raw database fields, emoji icons, missing interactive controls (e.g., no Save button on Settings), and lack of responsive containment.

| Page | URL | Screenshot | Broken Items | Ugly Items | Incomplete Items |
|------|-----|------------|--------------|------------|------------------|
| **1. Landing** | `/` | `docs/ui_audit/landing.png` | 3 | 3 | 3 |
| **2. Login** | `/login` | `docs/ui_audit/login.png` | 2 | 3 | 3 |
| **3. Onboarding** | `/onboarding` | `docs/ui_audit/onboarding.png` | 2 | 4 | 3 |
| **4. Overview** | `/dashboard` | `docs/ui_audit/dashboard.png` | 3 | 3 | 3 |
| **5. Job Discovery** | `/dashboard/jobs` | `docs/ui_audit/jobs.png` | 3 | 3 | 3 |
| **6. Manual Tracking** | `/dashboard/manual` | `docs/ui_audit/manual.png` | 2 | 3 | 4 |
| **7. Applications** | `/dashboard/applications` | `docs/ui_audit/applications.png` | 2 | 3 | 3 |
| **8. Profile** | `/dashboard/profile` | `docs/ui_audit/profile.png` | 2 | 4 | 3 |
| **9. Settings** | `/dashboard/settings` | `docs/ui_audit/settings.png` | 2 | 3 | 4 |

---

## Detailed Page-by-Page Audit

---

### 1. Landing Page (`/`)
*Screenshot: `docs/ui_audit/landing.png`*

#### 🔴 Broken
1. **Missing Nav Target Sections**: Header navigation links (`The experience`, `How it works`, `Your controls`, `FAQ`) target anchors (`#experience`, `#how-it-works`, `#controls`, `#faq`), but **the corresponding section blocks are entirely absent in `static/index.html`**, resulting in dead links.
2. **Enormous Blank Body Gap**: Hundreds of vertical pixels between the hero section and footer render as empty, blank `#F6F0E7` space.
3. **Hero Layout Collision on Viewport Resize**: The 3D robot canvas and overlaid telemetry badges (`Senior Product Designer`, `AI Companion Status`, `Active Queue`) overlap or cause clipping at narrow widths (< 1024px).

#### 🟡 Ugly
1. **Barren Below-the-Fold Area**: The landing page looks like an unfinished skeleton due to missing feature cards, workflow diagrams, and testimonials.
2. **Footer Social Icons**: Rendered as plain text characters (`in`, `gh`, `𝕏`) rather than styled SVG brand icons with hover states.
3. **Inconsistent Typography**: Headings mix font styles without uniform letter-spacing and weight hierarchy across hero elements.

#### ⚪ Incomplete
1. **No Core Product Sections**: Lacks "How It Works" 3-step conversion funnel (Discovery → Match & Score → Auto Apply), "Your Controls" (daily caps & human oversight), and FAQ accordions.
2. **Missing SEO Meta Tags**: Lacks Open Graph tags (`og:title`, `og:description`, `og:image`), twitter card tags, and descriptive meta tags.
3. **Primary CTA Link**: "Launch Applivo" links to `/onboarding`, but lacks secondary onboarding detection (if already onboarded, should direct to `/dashboard`).

---

### 2. Login Page (`/login`)
*Screenshot: `docs/ui_audit/login.png`*

#### 🔴 Broken
1. **Credential Mismatch**: Form asks for Email, Phone, and GitHub Profile instead of standard administrative/user authentication against `DASHBOARD_PASSWORD`.
2. **No Error Feedback UI**: When submitting invalid data or failing verification, there is no styled inline alert banner or error summary; failures occur silently or via browser defaults.

#### 🟡 Ugly
1. **Isolated Floating Card**: The form card floats centered in a stark empty screen with no background texture, ambient glow, or branding illustration.
2. **Status Indicator Dot**: Uses a raw unicode text bullet (`● ACCESS GATE`) instead of a modern pulsing SVG badge.
3. **Missing Back Navigation**: No "Back to Home" or "Return to Landing" link on the card.

#### ⚪ Incomplete
1. **Missing Autocomplete**: Lacks `autocomplete="email"`, `autocomplete="tel"`, and `autocomplete="username"` attributes.
2. **No Remember Me / Session Option**: No toggle to persist authentication tokens.
3. **No Password Field / SSO Option**: Lacks clear user messaging on whether login is passwordless or token-gated.

---

### 3. Onboarding Page (`/onboarding`)
*Screenshot: `docs/ui_audit/onboarding.png`*

#### 🔴 Broken
1. **Unvalidated Submission Error Handling**: Form submit triggers `/api/onboarding` via client-side fetch, but missing or invalid fields fail without an accessible error summary block.
2. **Toggle Alignment Glitch**: "Toggle / Select All" button for Work Modes is misaligned against the section label and can overlap on smaller viewports.

#### 🟡 Ugly
1. **Massive Monolithic Form**: All 6 sections are rendered in a single, endlessly tall scrolling card without a step-by-step progress stepper or progressive disclosure.
2. **Tab Button Disconnect**: "Auto-Fill with Resume" and "Fill Details Manually" appear as disconnected boxes rather than a unified segment control.
3. **Emoji in Selection Badges**: Work Mode checkboxes embed emojis (`🌐 Remote`, `🏢 Hybrid`, `📍 On-Site`), violating the design system's no-emoji rule.
4. **Section Numbering**: Numbered headers (`1. Identity & Contact Details`) use plain bold black text without visual badges or accent styling.

#### ⚪ Incomplete
1. **Step Progress Bar Missing**: No visual progress indicator (e.g., "Step 1 of 4 • 25% completed").
2. **Dropzone State Animations**: Lacks dragover animation, upload progress feedback, or pulsing indicator during resume parsing.
3. **Inline Validation**: Missing real-time client-side validation badges on email, phone, and URLs before submission.

---

### 4. Dashboard Overview (`/dashboard`)
*Screenshot: `docs/ui_audit/dashboard.png`*

#### 🔴 Broken
1. **Cramped Telemetry Cells**: Job titles in Recent Telemetry (`pinterest — Master's Machine Learning Internship 2027 (USA)`) wrap into 4-5 narrow lines because the column is squeezed by the Autopilot Stream card.
2. **Dead Header CTA**: "Manage Queue" button in the Flight Deck header lacks a functional destination or trigger.
3. **Stream Footer Link**: "View complete queue →" link at the bottom of the stream does not point to a filtered queue view.

#### 🟡 Ugly
1. **Emoji Stat Card Icons**: Uses emojis (`📦`, `⏳`, `⚠️`, `🌐`) for metric cards, violating the strict SVG icon standard.
2. **Inconsistent Status Badges**: Table displays raw uppercase text (`SCORED`, `SKIPPED_NOT_INTERN`) without uniform colored pill badges.
3. **Brownish Header Background**: Table header uses `#eee7db`, clashing with the white card backgrounds and warm `#F6F0E7` layout.

#### ⚪ Incomplete
1. **Telemetry Empty State**: No visual empty-state illustration or placeholder when no applications exist.
2. **Metric Trend Indicators**: Stat cards lack relative delta indicators (e.g., "+30 discovered today", "Daily cap: 5").
3. **Autopilot Stream Job Links**: Stream entries cannot be clicked to open the corresponding job posting.

---

### 5. Job Discovery (`/dashboard/jobs`)
*Screenshot: `docs/ui_audit/jobs.png`*

#### 🔴 Broken
1. **Table Squeezing & Overflow**: 9 columns (`JOB TITLE`, `COMPANY`, `LOCATION`, `TYPE`, `SCORE`, `ATS SOURCE`, `METHOD`, `POSTED`, `ACTION`) are crammed horizontally without an explicit scrollable container, causing text truncation.
2. **Search Input Placement**: The search bar is isolated in the far top right without an icon, clear button, or debounce indicator.
3. **Action Column Button Missing Label**: Action column contains an ambiguous orange circle/arrow button with no text ("Apply" or "View") or tooltip.

#### 🟡 Ugly
1. **Company Name Inconsistencies**: Company names mix lowercase (`stripe`, `ramp`) with PascalCase (`GitLab`, `CodeForAI`).
2. **Unstyled Score Display**: Scored jobs show plain `4/10` or `—` with no visual progress bar or color coding (high vs. low).
3. **Filter Tabs**: Tabs (`All`, `Auto-Apply`, `Manual`, `Remote`, `Full-time`) lack active pill styling and counter badges.

#### ⚪ Incomplete
1. **DOM Bloat / Lack of Pagination**: 3,890 jobs rendered into a single massive DOM table causes scroll jank and memory spikes.
2. **Sort Controls Missing**: No ability to sort by Match Score, Date Posted, or Company Name.
3. **Zero-Result Search State**: No friendly empty state when a search term matches 0 jobs.

---

### 6. Manual Tracking (`/dashboard/manual`)
*Screenshot: `docs/ui_audit/manual.png`*

#### 🔴 Broken
1. **Action Button Stacking**: "Website ↗" link, "Mark Applied" button, and "Skip" link are crammed into a tiny cell. "Mark Applied" is an intense solid orange block that dwarfs other elements.
2. **Pending Transition Lacks Notes**: For jobs requiring manual apply, there is no way to enter submission confirmation numbers or notes.

#### 🟡 Ugly
1. **Repetitive Table Rows**: Hundreds of identical "Ramp" rows repeat endlessly without visual grouping.
2. **Filter Tabs Lack Counters**: Tabs (`All`, `Pending`, `Applied`, `Skipped`) have no counts or active indicators.
3. **Inconsistent Status Badges**: Uses yellow/orange pills for `PENDING` but plain text for `SCORED` and `SKIPPED_NOT_INTERN`.

#### ⚪ Incomplete
1. **Company Filter Missing**: No dropdown to filter manual applications by specific employer.
2. **Bulk Actions Missing**: No way to bulk "Mark Applied" or "Skip" across selected jobs.
3. **Empty State Missing**: No styled empty state when filtering by `Applied` or `Skipped`.
4. **Search Bar Missing**: Manual tracking page has no search input unlike `/dashboard/jobs`.

---

### 7. Applications Page (`/dashboard/applications`)
*Screenshot: `docs/ui_audit/applications.png`*

#### 🔴 Broken
1. **Empty Details and Action Columns**: The table reserves header space for `DETAILS` and `ACTION`, but the cells below are completely blank across all rows.
2. **Filter Tabs Lack Live Counts**: Tabs (`All`, `Pending`, `Applied`, `Failed`) show no item counts.

#### 🟡 Ugly
1. **Unstyled Status Text**: `SKIPPED_NOT_INTERN` and `SCORED` render as plain uppercase text without colored pill containers.
2. **Monotonous Table Height**: An unbroken vertical wall of rows without zebra striping or card segmentation.
3. **Brown Table Header**: Same clashing `#eee7db` table header as the other tables.

#### ⚪ Incomplete
1. **Pending Reason Collapsible Missing**: For `PENDING` applications, the failure/hold reason (`CUSTOM_QUESTION`, `SUBMIT_BUTTON_NOT_FOUND`) is not visible or interactive.
2. **Screenshot Preview Missing**: No thumbnail or camera icon button to view pre-submission screenshots stored in `screenshots/`.
3. **Inline Resolve Action**: No quick action to resolve or approve pending applications directly from this table.

---

### 8. Profile Page (`/dashboard/profile`)
*Screenshot: `docs/ui_audit/profile.png`*

#### 🔴 Broken
1. **Raw Resume Text Dump**: The "Resume Summary" card dumps an unformatted, unpunctuated wall of text (`MD TUFAIL ANWARComputer Science Engineering Student...`) without line breaks or structure.
2. **Run-on Project Descriptions**: "Featured Projects" text runs together as a single unformatted paragraph.

#### 🟡 Ugly
1. **Comma-Separated Skills/Tech**: Key Skills and Technologies render as raw comma-separated text strings inside a beige box rather than interactive tag chips.
2. **Preferred Roles as Raw Text**: Multiple role targets are printed as comma-separated text.
3. **Header Emoji**: "Edit Profile in Onboarding ✍️" button uses an emoji pencil, violating design guidelines.
4. **Autopilot Mode Indicator**: Displayed as static text "Active" rather than a styled badge or toggle switch.

#### ⚪ Incomplete
1. **Resume File Actions**: No download or PDF preview button for `Md_Tufail_Anwar.pdf`.
2. **Profile Completion Meter**: Lacks a visual completion percentage bar (e.g. "Profile 95% Complete").
3. **Clickable Social Links**: LinkedIn, GitHub, and Portfolio URLs are displayed as plain static text rather than clickable outbound links with brand icons.

---

### 9. Settings Page (`/dashboard/settings`)
*Screenshot: `docs/ui_audit/settings.png`*

#### 🔴 Broken
1. **No Save Button**: There is **no Save or Submit button** on the entire settings page! Editing the Daily application limit has no way to be saved to the database or config.
2. **Unpersisted Toggle**: The Auto Apply toggle switch does not trigger an API save call or display a confirmation state.

#### 🟡 Ugly
1. **Static Target Company Chips**: Company chips are read-only with no ability to add, remove, or search companies.
2. **Resume Card Glyph**: Uses a generic document glyph and static badge without action buttons.
3. **Excessive Whitespace**: Below the two cards, more than half of the page is completely empty.

#### ⚪ Incomplete
1. **Notification Settings Missing**: No UI to inspect Telegram bot connection, chat ID, or trigger a test alert.
2. **Threshold / Confidence Slider Missing**: No controls for AI Match Score threshold (e.g. minimum score 7/10 to auto-apply).
3. **Toast Feedback Missing**: No save confirmation toast notification system.
4. **Danger Zone / Reset Missing**: No controls to clear logs or reset rate-limit counters.

---

## Action Plan Mapping (Tasks 54–63)

Each finding above directly correlates to a planned task in `frontend_completion_plan.md`:
- **Task 54**: Landing Page Fix (`/`)
- **Task 55**: Login Page Fix (`/login`)
- **Task 56**: Onboarding Page Fix (`/onboarding`)
- **Task 57**: Dashboard Overview Fix (`/dashboard`)
- **Task 58**: Job Discovery Page Fix (`/dashboard/jobs`)
- **Task 59**: Manual Tracking Page Fix (`/dashboard/manual`)
- **Task 60**: Applications Page Fix (`/dashboard/applications`)
- **Task 61**: Profile Page Fix (`/dashboard/profile`)
- **Task 62**: Settings Page Fix (`/dashboard/settings`)
- **Task 63**: Final Visual QA & Verification across all pages
