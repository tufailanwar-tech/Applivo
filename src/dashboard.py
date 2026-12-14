import os
import sys
import html
import json
import sqlite3
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from db import DB_PATH, init_db, load_profile_json, get_profile_from_db, save_profile_to_db, PROFILE_PATH
from resume_parser import parse_resume_text, extract_text_from_pdf

SCREENSHOTS_DIR = Path(__file__).resolve().parent.parent / "screenshots"
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "admin123")

COMPANY_DISPLAY_NAMES = {
    "gitlab": "GitLab",
    "stripe": "Stripe",
    "spotify": "Spotify",
    "palantir": "Palantir",
    "openai": "OpenAI",
    "ramp": "Ramp",
    "hashicorp": "HashiCorp",
    "automattic": "Automattic",
    "pinterest": "Pinterest",
    "datadog": "Datadog",
    "roblox": "Roblox",
    "samsara": "Samsara",
    "duolingo": "Duolingo",
    "cloudflare": "Cloudflare",
    "affirm": "Affirm",
    "twitch": "Twitch",
    "mongodb": "MongoDB",
    "replit": "Replit",
    "codeforai": "CodeForAI",
}

def display_name(slug: str) -> str:
    """Format company slug into polished brand display name."""
    if not slug:
        return ""
    return COMPANY_DISPLAY_NAMES.get(slug.lower(), slug.title() if slug.islower() else slug)

def _profile_complete(profile: dict) -> bool:
    """Check whether profile has essential fields filled out."""
    return bool(profile.get("first_name") and profile.get("email"))


def _read_template(name):
    """Read an HTML template from static/."""
    path = STATIC_DIR / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return f"<html><body><h1>Template {name} not found</h1></body></html>"


def _dashboard_page(page_content, active=""):
    """Wrap page content in the dashboard shell."""
    base = _read_template("dashboard_base.html")
    return base.format(
        page_content=page_content,
        active_overview="active" if active == "overview" else "",
        active_jobs="active" if active == "jobs" else "",
        active_applications="active" if active == "applications" else "",
        active_manual="active" if active == "manual" else "",
        active_profile="active" if active == "profile" else "",
        active_settings="active" if active == "settings" else "",
    )


def _get_stats():
    """Get application status counts."""
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT status, COUNT(*) FROM applications GROUP BY status").fetchall()
        return dict(rows)


def _render_overview():
    """Render dashboard overview page with flight-deck layout."""
    stats = _get_stats()
    applied = stats.get("APPLIED", 0)
    pending = stats.get("PENDING", 0)
    failed = stats.get("FAILED", 0) + stats.get("PERMANENT_FAIL", 0)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        total_discovered = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        recent = conn.execute("""
            SELECT a.id, a.status, a.score, a.pending_reason,
                   j.company, j.title, j.source, j.url
            FROM applications a JOIN jobs j ON a.job_id = j.id
            ORDER BY a.updated_at DESC LIMIT 10
        """).fetchall()

        activities = conn.execute("""
            SELECT a.updated_at, a.status, a.score, j.company, j.title, j.url
            FROM applications a JOIN jobs j ON a.job_id = j.id
            ORDER BY a.updated_at DESC LIMIT 5
        """).fetchall()

    recent_rows = ""
    for r in recent:
        status_raw = (r["status"] or "UNKNOWN").upper()
        badge = status_raw.lower()
        score = r["score"]
        if score is not None:
            if score >= 7:
                score_badge = f'<span class="score-badge score-high">{score}/10</span>'
            elif score >= 4:
                score_badge = f'<span class="score-badge score-mid">{score}/10</span>'
            else:
                score_badge = f'<span class="score-badge score-low">{score}/10</span>'
        else:
            score_badge = '<span class="score-badge score-none">—</span>'
        cname = display_name(r["company"] or "")
        title = r["title"] or "Untitled Role"
        job_url = r["url"] or "#"
        recent_rows += f"""
        <tr data-status="{status_raw}">
          <td><strong>{cname}</strong></td>
          <td class="font-medium"><a href="{job_url}" target="_blank" class="table-link">{title}</a></td>
          <td><span class="source-tag">{r['source']}</span></td>
          <td>{score_badge}</td>
          <td><span class="status-badge {badge}">{status_raw}</span></td>
        </tr>
        """

    stream_items = ""
    if activities:
        for act in activities:
            st = (act["status"] or "UNKNOWN").upper()
            comp = display_name(act["company"] or "")
            title = act["title"] or "Untitled Role"
            time_str = str(act["updated_at"] or "recently")[:19]
            job_url = act["url"] or "#"
            if st == "APPLIED":
                label = f"Submitted application for <strong>{comp}</strong> — {title}"
            elif st == "PENDING":
                label = f"Flagged for review: <strong>{comp}</strong> — {title}"
            elif "FAIL" in st:
                label = f"Submission error on <strong>{comp}</strong>"
            else:
                label = f"Processed role for <strong>{comp}</strong> — {title}"

            stream_items += f"""
            <div class="dash-stream-item">
              <span class="stream-dot status-{st.lower()}"></span>
              <div class="stream-content">
                <a href="{job_url}" target="_blank" class="stream-link">
                  <div class="stream-text">{label}</div>
                </a>
                <div class="stream-time">{time_str}</div>
              </div>
            </div>
            """
    else:
        stream_items = """
        <div class="dash-stream-empty">
          <span>Autopilot is active. Run pipeline to discover and apply to opportunities.</span>
        </div>
        """

    content = f"""
    <!-- Cockpit Welcome Banner -->
    <div class="dash-cockpit-banner">
      <div class="cockpit-info">
        <div class="cockpit-pill">
          <span class="cockpit-pulse"></span>
          <span>Autopilot Online & Active</span>
        </div>
        <h1 class="cockpit-title">Flight Deck</h1>
        <p class="cockpit-sub">Real-time telemetry and automation status for your career pipeline.</p>
      </div>
      <div class="cockpit-actions">
        <a href="/dashboard/jobs" class="btn-primary btn-sm">Explore Jobs →</a>
        <a href="/dashboard/applications" class="btn-secondary btn-sm">Manage Queue</a>
      </div>
    </div>

    <!-- Stat Metrics Row -->
    <div class="dash-stats">
      <div class="dash-stat">
        <div class="dash-stat-top">
          <span class="stat-icon-badge">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>
          </span>
          <span class="stat-badge-trend text-success">Daily cap: 5</span>
        </div>
        <div class="dash-stat-num">{applied}</div>
        <div class="dash-stat-label">Submitted Applications</div>
      </div>
      <div class="dash-stat">
        <div class="dash-stat-top">
          <span class="stat-icon-badge">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </span>
          <span class="stat-badge-trend text-gold">Action Required</span>
        </div>
        <div class="dash-stat-num">{pending}</div>
        <div class="dash-stat-label">Pending Review</div>
      </div>
      <div class="dash-stat">
        <div class="dash-stat-top">
          <span class="stat-icon-badge">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
          </span>
          <span class="stat-badge-trend text-accent">Auto-Recovery</span>
        </div>
        <div class="dash-stat-num">{failed}</div>
        <div class="dash-stat-label">Failed / Retrying</div>
      </div>
      <div class="dash-stat">
        <div class="dash-stat-top">
          <span class="stat-icon-badge">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>
          </span>
          <span class="stat-badge-trend">Live ATS Boards</span>
        </div>
        <div class="dash-stat-num">{total_discovered}</div>
        <div class="dash-stat-label">Total Discovered</div>
      </div>
    </div>

    <!-- 2-Column Split: Activity Table & AI Stream -->
    <div class="dash-overview-grid">
      <!-- Left: Recent Activity -->
      <div class="dash-card-section">
        <div class="dash-section-header">
          <h3 class="dash-section-title">Recent Application Telemetry</h3>
        </div>
        <div class="dash-table-wrap">
          <table class="dash-table">
            <thead>
              <tr>
                <th>Company</th>
                <th>Job Title</th>
                <th>Source</th>
                <th>Score</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {recent_rows if recent_rows else '<tr><td colspan="5" class="dash-empty-cell">No applications recorded yet. Launch the pipeline to begin.</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>

      <!-- Right: AI Stream Feed -->
      <div class="dash-stream-card">
        <div class="dash-section-header">
          <h3 class="dash-section-title">AI Autopilot Stream</h3>
        </div>
        <div class="dash-stream-body">
          {stream_items}
        </div>
        <div class="dash-stream-footer">
          <a href="/dashboard/applications" class="stream-footer-link">View complete queue →</a>
        </div>
      </div>
    </div>
    """
    return _dashboard_page(content, active="overview")


def _bucket_badge(bucket: str) -> str:
    """Render a location bucket badge ('india', 'remote', 'outside_india')."""
    b = (bucket or "outside_india").strip().lower()
    if b == "india":
        return '<span class="status-badge applied">India</span>'
    if b == "remote":
        return '<span class="status-badge scored">Remote</span>'
    return '<span class="status-badge queued">Outside India</span>'


def _render_jobs(page: int = 1, page_size: int = 25, bucket_filter: str = "all"):
    """Render jobs listing page with rich discovery table, location bucket tabs, pagination, and dual application paths."""
    init_db()
    bkey = (bucket_filter or "all").strip().lower()
    if bkey not in {"all", "india", "remote", "outside_india"}:
        bkey = "all"
    where_sql = "" if bkey == "all" else "WHERE COALESCE(j.location_bucket, 'outside_india') = ?"
    where_params = () if bkey == "all" else (bkey,)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        total_jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        india_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE COALESCE(location_bucket, 'outside_india') = 'india'").fetchone()[0]
        remote_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE COALESCE(location_bucket, 'outside_india') = 'remote'").fetchone()[0]
        outside_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE COALESCE(location_bucket, 'outside_india') = 'outside_india'").fetchone()[0]
        auto_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE apply_method = 'auto'").fetchone()[0]
        manual_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE COALESCE(apply_method, 'manual') = 'manual'").fetchone()[0]
        fulltime_count = conn.execute("SELECT COUNT(*) FROM jobs WHERE LOWER(COALESCE(employment_type, title)) LIKE '%full%'").fetchone()[0]

        filtered_jobs = conn.execute(f"SELECT COUNT(*) FROM jobs j {where_sql}", where_params).fetchone()[0]
        total_pages = max(1, (filtered_jobs + page_size - 1) // page_size)
        page = min(max(1, page), total_pages)
        offset = (page - 1) * page_size

        jobs = conn.execute(f"""
            SELECT j.id, j.company, j.title, j.source, j.url, j.location,
                   COALESCE(j.location_bucket, 'outside_india') AS location_bucket,
                   j.employment_type, COALESCE(j.apply_method, 'manual') AS apply_method, j.posted_at,
                   a.score, a.status
            FROM jobs j
            LEFT JOIN applications a ON a.job_id = j.id
            {where_sql}
            ORDER BY a.score DESC, j.collected_at DESC
            LIMIT ? OFFSET ?
        """, (*where_params, page_size, offset)).fetchall()

    start_idx = offset + 1 if filtered_jobs > 0 else 0
    end_idx = min(offset + page_size, filtered_jobs)

    rows = ""
    for j in jobs:
        score = j["score"]
        if score is not None:
            if score >= 7:
                score_badge = f'<span class="score-badge score-high">{score}/10</span>'
            elif score >= 4:
                score_badge = f'<span class="score-badge score-mid">{score}/10</span>'
            else:
                score_badge = f'<span class="score-badge score-low">{score}/10</span>'
        else:
            score_badge = '<span class="score-badge score-none">—</span>'

        cname = display_name(j["company"] or "")
        title = j["title"] or "Untitled Role"
        emp_type = j["employment_type"] or ("Full-time" if "full" in title.lower() else "—")
        loc = j["location"] or "Remote"
        method = (j["apply_method"] or "manual").lower()
        method_badge = f'<span class="source-tag method-{method}">{method.upper()}</span>'
        posted = str(j["posted_at"] or "—")[:10] if j["posted_at"] else "—"
        job_url = j["url"] or "#"

        if method == "auto":
            action_btn = '<a href="/dashboard/applications" class="btn-primary btn-sm btn-action-job">Auto Apply →</a>'
        else:
            action_btn = f'<a href="{job_url}" target="_blank" class="btn-secondary btn-sm btn-action-job">Website ↗</a>'

        rows += f"""
        <tr data-method="{method}" data-loc="{loc.lower()}" data-emp="{emp_type.lower()}" data-search="{cname.lower()} {title.lower()}">
          <td class="font-medium" style="max-width:220px;"><a href="{job_url}" target="_blank" class="table-link" title="{title}">{title}</a></td>
          <td><strong>{cname}</strong></td>
          <td class="text-muted" style="max-width:180px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="{loc}">{loc} {_bucket_badge(j['location_bucket'])}</td>
          <td><span class="type-pill">{emp_type}</span></td>
          <td>{score_badge}</td>
          <td><span class="source-tag">{j['source']}</span></td>
          <td>{method_badge}</td>
          <td class="text-muted text-sm">{posted}</td>
          <td style="min-width:120px;white-space:nowrap;">{action_btn}</td>
        </tr>
        """

    content = f"""
    <div class="dash-header-block">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:16px;">
        <div>
          <h1 class="dash-page-title">Discover Jobs</h1>
          <p class="dash-page-subtitle">Real opportunities monitored across integrated company boards and ATS sources.</p>
        </div>
        <div class="search-input-wrap">
          <svg class="search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input type="text" id="job-search" placeholder="Search by title, company..." oninput="filterJobs()" class="dash-search-input">
        </div>
      </div>
    </div>

    <div class="dash-filter-bar">
      <a href="?bucket=all&page=1" class="dash-filter-btn {'active' if bkey == 'all' else ''}" style="text-decoration:none;">All <span class="tab-count-badge">{total_jobs}</span></a>
      <a href="?bucket=india&page=1" class="dash-filter-btn {'active' if bkey == 'india' else ''}" style="text-decoration:none;">India <span class="tab-count-badge">{india_count}</span></a>
      <a href="?bucket=remote&page=1" class="dash-filter-btn {'active' if bkey == 'remote' else ''}" style="text-decoration:none;">Remote <span class="tab-count-badge">{remote_count}</span></a>
      <a href="?bucket=outside_india&page=1" class="dash-filter-btn {'active' if bkey == 'outside_india' else ''}" style="text-decoration:none;">Outside India <span class="tab-count-badge">{outside_count}</span></a>
      <button class="dash-filter-btn job-tab" data-tab="auto" onclick="setJobTab('auto', this)">Auto-Apply <span class="tab-count-badge">{auto_count}</span></button>
      <button class="dash-filter-btn job-tab" data-tab="manual" onclick="setJobTab('manual', this)">Manual <span class="tab-count-badge">{manual_count}</span></button>
      <button class="dash-filter-btn job-tab" data-tab="fulltime" onclick="setJobTab('fulltime', this)">Full-time <span class="tab-count-badge">{fulltime_count}</span></button>
    </div>

    <div class="dash-card-section">
      <div class="dash-table-wrap">
        <table class="dash-table">
          <thead>
            <tr>
              <th>Job Title</th>
              <th>Company</th>
              <th>Location</th>
              <th>Type</th>
              <th>Score</th>
              <th>ATS Source</th>
              <th>Method</th>
              <th>Posted</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="jobs-table-body">
            {rows if rows else '<tr><td colspan="9" class="dash-empty-cell">No jobs collected yet. Run the pipeline to discover opportunities.</td></tr>'}
          </tbody>
        </table>
      </div>
      <div class="dash-pagination">
        <div class="pagination-info">Showing {start_idx}–{end_idx} of {filtered_jobs} jobs</div>
        <div class="pagination-nav">
          <a href="?bucket={bkey}&page={page-1}" class="pagination-btn {'disabled' if page <= 1 else ''}">← Previous</a>
          <span class="pagination-current">Page {page} of {total_pages}</span>
          <a href="?bucket={bkey}&page={page+1}" class="pagination-btn {'disabled' if page >= total_pages else ''}">Next →</a>
        </div>
      </div>
    </div>
    """
    return _dashboard_page(content, active="jobs")


def _render_manual():
    """Render manual application tracking page."""
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        items = conn.execute("""
            SELECT j.id AS job_id, j.company, j.title, j.source, j.url, j.location,
                   j.employment_type, j.apply_method,
                   a.id AS app_id, a.status, a.score, a.manual_outcome, a.pending_reason, a.updated_at
            FROM jobs j
            LEFT JOIN applications a ON a.job_id = j.id
            WHERE j.apply_method = 'manual' OR a.manual_outcome IS NOT NULL
            ORDER BY COALESCE(a.updated_at, j.collected_at) DESC
            LIMIT 100
        """).fetchall()

    rows = ""
    for item in items:
        raw_status = (item["manual_outcome"] or item["status"] or "PENDING").upper()
        if raw_status in ("APPLIED", "SKIPPED"):
            status = raw_status
        elif raw_status == "SKIPPED_NOT_INTERN":
            status = "SKIPPED"
        else:
            status = "PENDING"
        badge = status.lower()
        cname = display_name(item["company"] or "")
        title = item["title"] or "Untitled Role"
        score = f"{item['score']}/10" if item["score"] is not None else "—"
        app_id = item["app_id"] or ""
        job_url = item["url"] or "#"

        if app_id:
            actions = f"""
            <div class="dash-action-group">
              <a href="{job_url}" target="_blank" class="btn-secondary btn-sm">Website ↗</a>
              <button onclick="recordManual('{app_id}', 'APPLIED')" class="btn-action-apply">Mark Applied</button>
              <button onclick="recordManual('{app_id}', 'SKIPPED')" class="btn-action-skip">Skip</button>
            </div>
            """
        else:
            actions = f"""
            <a href="{job_url}" target="_blank" class="btn-secondary btn-sm">Apply on Website ↗</a>
            """

        rows += f"""
        <tr data-status="{status}">
          <td><strong>{cname}</strong></td>
          <td class="font-medium"><a href="{job_url}" target="_blank" class="table-link">{title}</a></td>
          <td class="text-muted">{item['location'] or 'Remote'}</td>
          <td><span class="source-tag">{item['source']}</span></td>
          <td><span class="score-badge">{score}</span></td>
          <td><span class="status-badge {badge}">{status}</span></td>
          <td>{actions}</td>
        </tr>
        """

    total_count = len(items)
    pending_count = sum(1 for it in items if ((it["manual_outcome"] or it["status"] or "PENDING").upper() not in ("APPLIED", "SKIPPED", "SKIPPED_NOT_INTERN")))
    applied_count = sum(1 for it in items if (it["manual_outcome"] or it["status"] or "").upper() == "APPLIED")
    skipped_count = sum(1 for it in items if (it["manual_outcome"] or it["status"] or "").upper() in ("SKIPPED", "SKIPPED_NOT_INTERN"))

    content = f"""
    <div class="dash-header-block">
      <h1 class="dash-page-title">Manual Applications</h1>
      <p class="dash-page-subtitle">Track opportunities requiring direct application or employer portal interaction.</p>
    </div>

    <div class="dash-filter-bar">
      <button class="dash-filter-btn active filter-tab" onclick="filterTab('ALL', this)">All <span class="tab-count-badge">{total_count}</span></button>
      <button class="dash-filter-btn filter-tab" onclick="filterTab('PENDING', this)">Pending <span class="tab-count-badge">{pending_count}</span></button>
      <button class="dash-filter-btn filter-tab" onclick="filterTab('APPLIED', this)">Applied <span class="tab-count-badge">{applied_count}</span></button>
      <button class="dash-filter-btn filter-tab" onclick="filterTab('SKIPPED', this)">Skipped <span class="tab-count-badge">{skipped_count}</span></button>
    </div>

    <div class="dash-card-section">
      <div class="dash-table-wrap">
        <table class="dash-table">
          <thead>
            <tr>
              <th>Company</th>
              <th>Job Title</th>
              <th>Location</th>
              <th>Source</th>
              <th>Score</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows if rows else '<tr><td colspan="7" class="dash-empty-cell">No manual applications pending.</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>
    """
    return _dashboard_page(content, active="manual")


def _render_login():
    """Render candidate login page (Email, Phone, GitHub)."""
    profile = get_profile_from_db() or {}
    existing_name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
    existing_email = profile.get("email", "")
    existing_phone = profile.get("phone", "")
    existing_github = profile.get("github_url", "")

    session_banner = ""
    if existing_email:
        display_user = existing_name if existing_name else existing_email
        session_banner = f"""
        <div class="login-session-banner">
          <div class="login-session-header">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
            <span>Active Candidate: {display_user}</span>
          </div>
          <div class="login-session-sub">Profile is configured with pipeline access. You can jump directly to your dashboard or re-anchor credentials below.</div>
          <a href="/dashboard" class="login-session-btn">Open Flight Deck Dashboard →</a>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Applivo — Candidate Login & Access Gate</title>
  <meta name="description" content="Sign in to Applivo with your candidate credentials to access the job application autopilot flight deck.">
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body class="login-page">

<div class="login-top-nav">
  <a href="/" class="login-back-btn">
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
    <span>Back to Home</span>
  </a>
</div>

<div class="login-card">
  <div class="onboarding-brand" style="margin-bottom:20px;">
    <a href="/" class="nav-logo" aria-label="Applivo Home" style="font-family:var(--font-heading);font-weight:800;letter-spacing:0.04em;">
      <span class="logo-text">APPL<em>IV</em>O</span>
    </a>
    <span class="onboarding-badge"><span class="cockpit-pulse"></span> Access Gate</span>
  </div>

  {session_banner}

  <div class="onboarding-header" style="margin-bottom:24px;border:none;padding:0;">
    <h1 class="onboarding-title" style="font-size:1.75rem;">Candidate Sign In</h1>
    <p class="onboarding-subtitle" style="font-size:0.92rem;">Enter your primary contact credentials. All automated applications, profile data, and Telegram alerts are anchored to this login.</p>
  </div>

  <div id="login-error" class="login-alert-box" style="display:none;" role="alert" aria-live="assertive">
    <svg class="login-alert-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
    <span id="login-error-msg"></span>
  </div>

  <form id="login-form" onsubmit="handleLoginSubmit(event)" novalidate>
    <div class="onboarding-field">
      <label class="onboarding-label" for="login_email">Email Address <span class="req">*</span></label>
      <div class="login-field-wrap">
        <input type="email" id="login_email" name="email" class="onboarding-input login-input-with-icon" required autocomplete="email" placeholder="name@example.com" value="{existing_email}">
        <svg class="login-field-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path><polyline points="22,6 12,13 2,6"></polyline></svg>
      </div>
      <span class="onboarding-hint">Used for job alerts, ATS verification, and employer notifications.</span>
    </div>

    <div class="onboarding-field">
      <label class="onboarding-label" for="login_phone">Phone / Mobile Number <span class="req">*</span></label>
      <div class="login-field-wrap">
        <input type="tel" id="login_phone" name="phone" class="onboarding-input login-input-with-icon" required autocomplete="tel" placeholder="+1 (555) 000-0000 or +91..." value="{existing_phone}">
        <svg class="login-field-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
      </div>
    </div>

    <div class="onboarding-field">
      <label class="onboarding-label" for="login_github">GitHub Profile / Username <span class="req">*</span></label>
      <div class="login-field-wrap">
        <input type="text" id="login_github" name="github" class="onboarding-input login-input-with-icon" required autocomplete="username" placeholder="github.com/username or username" value="{existing_github}">
        <svg class="login-field-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"></path></svg>
      </div>
      <span class="onboarding-hint">Anchors your technical portfolio for intelligent role matching.</span>
    </div>

    <button type="submit" id="login-btn" class="btn-primary" style="width:100%;margin-top:14px;padding:14px;font-size:1rem;justify-content:center;">
      Continue to Setup <span class="arrow">→</span>
    </button>
  </form>
</div>

<script>
function showLoginError(msg) {{
  const errBox = document.getElementById('login-error');
  const msgEl = document.getElementById('login-error-msg');
  if (errBox && msgEl) {{
    msgEl.textContent = msg;
    errBox.style.display = 'flex';
    errBox.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
  }}
}}

async function handleLoginSubmit(e) {{
  e.preventDefault();
  const errBox = document.getElementById('login-error');
  if (errBox) errBox.style.display = 'none';

  const email = (document.getElementById('login_email')?.value || '').trim();
  const phone = (document.getElementById('login_phone')?.value || '').trim();
  let github = (document.getElementById('login_github')?.value || '').trim();

  if (!email) {{
    showLoginError('Please enter your email address.');
    return;
  }}
  if (!email.includes('@') || !email.includes('.')) {{
    showLoginError('Please enter a valid email address (e.g., name@example.com).');
    return;
  }}
  if (!phone) {{
    showLoginError('Please enter your mobile phone number.');
    return;
  }}
  if (phone.length < 7) {{
    showLoginError('Please enter a valid phone number with area code.');
    return;
  }}
  if (!github) {{
    showLoginError('Please enter your GitHub profile URL or username.');
    return;
  }}

  const btn = document.getElementById('login-btn');
  btn.disabled = true;
  btn.innerHTML = 'Verifying Credentials...';

  try {{
    const res = await fetch('/api/login', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ email, phone, github }})
    }});
    const data = await res.json();
    if (res.ok && data.status === 'ok') {{
      window.location.href = data.redirect || '/onboarding/choice';
    }} else {{
      showLoginError(data.detail || 'Sign-in verification failed. Please try again.');
      btn.disabled = false;
      btn.innerHTML = 'Continue to Setup <span class="arrow">→</span>';
    }}
  }} catch (err) {{
    showLoginError('Network connection error. Could not connect to dashboard server.');
    btn.disabled = false;
    btn.innerHTML = 'Continue to Setup <span class="arrow">→</span>';
  }}
}}
</script>
</body>
</html>"""


def _render_onboarding_choice():
    """Render post-login choice page: Manual Filling vs Through Resume."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Applivo — Profile Setup Method</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body class="choice-page">
<div class="choice-card choice-card-wide">
  <div class="onboarding-brand" style="margin-bottom:16px;">
    <a href="/" class="nav-logo" aria-label="Applivo Home" style="font-family:var(--font-heading);font-weight:800;letter-spacing:0.04em;">
      <span class="logo-text">APPL<em>IV</em>O</span>
    </a>
    <span class="onboarding-badge"><span class="cockpit-pulse"></span> Step 1 of 2</span>
  </div>

  <div class="onboarding-header" style="margin-bottom:20px;border:none;padding:0;">
    <h1 class="onboarding-title" style="font-size:2rem;">How would you like to set up your profile?</h1>
    <p class="onboarding-subtitle">Choose between filling out your details manually or uploading your resume for instant auto-fill.</p>
  </div>

  <div class="choice-option-grid">
    <div class="choice-option-card" id="choice-manual-card" onclick="selectSetupOption('manual')">
      <span class="choice-option-icon"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg></span>
      <h3 class="choice-option-title">Fill Manually</h3>
      <p class="choice-option-desc">Start fresh with your login details. Enter your college, projects, and preferences step-by-step.</p>
      <div style="margin-top:auto;">
        <span class="btn-secondary btn-sm" style="pointer-events:none;">Continue Manually →</span>
      </div>
    </div>

    <div class="choice-option-card" id="choice-resume-card" onclick="selectSetupOption('resume')">
      <span class="choice-option-icon"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg></span>
      <h3 class="choice-option-title">Through Resume</h3>
      <p class="choice-option-desc">Upload your PDF resume. Applivo will automatically parse your college, skills, projects, and experience to pre-fill the form.</p>
      <div style="margin-top:auto;">
        <span class="btn-primary btn-sm" style="pointer-events:none;">Upload Resume & Auto-fill →</span>
      </div>
    </div>
  </div>

  <!-- Resume Upload Dropzone (Revealed when Through Resume is chosen) -->
  <div id="choice-upload-container" style="display:none;margin-top:20px;">
    <div class="onboarding-dropzone" id="choice-dropzone" onclick="document.getElementById('choice-file-input').click()">
      <span class="onboarding-dropzone-icon"><svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg></span>
      <h4 class="onboarding-dropzone-title">Drop your resume PDF here or click to browse</h4>
      <p class="onboarding-dropzone-sub">Upload PDF format. Fields will be extracted and auto-filled in seconds.</p>
      <input type="file" id="choice-file-input" accept=".pdf" style="display:none;" onchange="handleChoiceResumeUpload(this.files)">
    </div>
    <div id="choice-upload-status" style="display:none;margin-top:14px;"></div>
  </div>

  <div style="margin-top:24px;display:flex;align-items:center;justify-content:space-between;">
    <a href="/login" class="btn-secondary" style="font-size:0.88rem;">← Back to Login</a>
  </div>
</div>

<script>
function selectSetupOption(option) {
  if (option === 'manual') {
    window.location.href = '/onboarding?mode=manual';
  } else if (option === 'resume') {
    document.getElementById('choice-manual-card').classList.remove('selected');
    document.getElementById('choice-resume-card').classList.add('selected');
    const upBox = document.getElementById('choice-upload-container');
    upBox.style.display = 'block';
    upBox.scrollIntoView({ behavior: 'smooth' });
  }
}

const dropzone = document.getElementById('choice-dropzone');
if (dropzone) {
  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    }, false);
  });
  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    }, false);
  });
  dropzone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    if (dt && dt.files && dt.files.length) {
      handleChoiceResumeUpload(dt.files);
    }
  }, false);
}

async function handleChoiceResumeUpload(files) {
  if (!files || !files.length) return;
  const file = files[0];
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    alert('Please upload a PDF format resume.');
    return;
  }

  const statusBox = document.getElementById('choice-upload-status');
  statusBox.style.display = 'block';
  statusBox.innerHTML = '<div style="background:rgba(232,93,36,0.1);padding:14px;border-radius:6px;color:var(--accent);font-weight:600;">🔄 Uploading and analyzing resume with AI... Please wait.</div>';

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/upload-resume', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (res.ok && data.status === 'ok') {
      statusBox.innerHTML = '<div style="background:rgba(79,125,90,0.15);padding:14px;border-radius:6px;color:var(--success);font-weight:600;">✅ Resume parsed successfully! Redirecting to pre-filled profile...</div>';
      setTimeout(() => {
        window.location.href = '/onboarding?mode=resume';
      }, 700);
    } else {
      statusBox.innerHTML = `<div style="background:rgba(232,93,36,0.1);padding:12px;border-radius:6px;color:var(--accent);">❌ ${data.detail || 'Failed to parse resume.'}</div>`;
    }
  } catch (err) {
    statusBox.innerHTML = '<div style="background:rgba(232,93,36,0.1);padding:12px;border-radius:6px;color:var(--accent);">❌ Network error uploading resume.</div>';
  }
}
</script>
</body>
</html>"""


def _render_onboarding(mode: str = ""):
    """Render comprehensive onboarding and profile configuration form with dual-mode autofill."""
    init_db()
    profile = get_profile_from_db()
    if not profile:
        try:
            profile = load_profile_json()
        except FileNotFoundError:
            profile = {}

    if mode == "manual":
        first_name = ""
        last_name = ""
        email = profile.get("email", "") or ""
        phone = profile.get("phone", "") or ""
        location = ""
        country = ""
        linkedin_url = profile.get("linkedin_url", "") or ""
        github_url = profile.get("github_url", "") or ""
        portfolio_url = ""
        college = ""
        college_location = ""
        education = ""
        grad_year = ""
        has_exp = True
        exp_str = ""
        exp_details = ""
        projects = ""
        project_list = []
        skills_str = ""
        tech_str = ""
        roles_str = "Software Engineer"
        locs_str = "Remote"
        work_modes = ["remote", "hybrid", "onsite"]
        emp_type = "full-time"
        resume_file = ""
    else:
        first_name = profile.get("first_name", "") or ""
        last_name = profile.get("last_name", "") or ""
        email = profile.get("email", "") or ""
        phone = profile.get("phone", "") or ""
        location = profile.get("location", "") or ""
        country = profile.get("country", "") or ""
        if not country and location and "," in location:
            country = location.split(",")[-1].strip()
        linkedin_url = profile.get("linkedin_url", "") or ""
        github_url = profile.get("github_url", "") or ""
        portfolio_url = profile.get("portfolio_url", "") or ""

        college = profile.get("college", "") or ""
        college_location = profile.get("college_location", "") or ""
        education = profile.get("education", "") or ""
        grad_year = profile.get("graduation_year", "") or ""

        has_exp = profile.get("has_experience", True)
        exp_years = profile.get("experience_years")
        if exp_years == 0 and "has_experience" not in profile:
            has_exp = False
        exp_str = str(exp_years) if (exp_years is not None and exp_years != 0) else ""
        exp_details = profile.get("experience_details", "") or ""
        projects = profile.get("projects", "") or ""
        project_list = profile.get("project_list", [])

        skills_val = profile.get("skills", [])
        skills_str = ", ".join(skills_val) if isinstance(skills_val, list) else str(skills_val or "")

        tech_val = profile.get("technologies", [])
        tech_str = ", ".join(tech_val) if isinstance(tech_val, list) else str(tech_val or "")

        roles_val = profile.get("preferred_roles", profile.get("field_preferences", []))
        roles_str = ", ".join(roles_val) if isinstance(roles_val, list) else str(roles_val or "")

        locs_val = profile.get("preferred_locations", profile.get("location_preferences", []))
        locs_str = ", ".join(locs_val) if isinstance(locs_val, list) else str(locs_val or "")

        raw_wm = profile.get("work_modes")
        if not raw_wm:
            single_wp = profile.get("work_preference", "remote")
            raw_wm = [m.strip().lower() for m in single_wp.split(",") if m.strip()]
        if not raw_wm:
            raw_wm = ["remote"]
        work_modes = [m.lower() for m in raw_wm]

        emp_type = (profile.get("employment_type") or "full-time").lower()

        resume_path = profile.get("resume_path", "")
        resume_file = ""
        if resume_path:
            full_res_path = Path(__file__).resolve().parent.parent / resume_path
            if full_res_path.exists():
                resume_file = full_res_path.name
            else:
                resume_path = ""

    if not project_list and projects:
        project_list = [{"name": "Featured Project", "link": "", "desc": projects}]
    initial_projects_json = json.dumps(project_list)

    is_complete = _profile_complete(profile)

    skip_banner = ""
    if is_complete:
        skip_banner = f"""
        <div style="background:rgba(79,125,90,0.12);border:1px solid var(--success);border-radius:var(--radius-sm);padding:14px 18px;margin-bottom:24px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
          <div>
            <strong style="color:var(--success);">Active Profile Ready</strong>
            <p style="font-size:0.86rem;color:var(--text-secondary);margin:0;">Your profile is already configured. You can update any fields below or continue straight to the dashboard.</p>
          </div>
          <a href="/dashboard" class="btn-primary btn-sm">Continue to Dashboard →</a>
        </div>
        """

    resume_card_display = ""
    if resume_file:
        resume_card_display = f"""
        <div class="onboarding-resume-box" id="attached-resume-card" style="margin-top:14px;flex-wrap:wrap;">
          <span style="font-size:1.6rem;">📄</span>
          <div style="flex:1;min-width:180px;">
            <strong id="attached-resume-name">{resume_file}</strong>
            <p class="onboarding-hint" style="margin:2px 0 0;">Stored in config directory for automated form submission.</p>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <span class="type-pill" style="background:rgba(79,125,90,0.15);color:var(--success);">Attached</span>
            <button type="button" class="btn-secondary btn-sm" onclick="deleteResume()" style="color:var(--accent);border-color:var(--accent);padding:4px 10px;font-size:0.8rem;">Delete Resume</button>
          </div>
        </div>
        """
    else:
        resume_card_display = """
        <div class="onboarding-resume-box" id="attached-resume-card" style="display:none;margin-top:14px;"></div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Applivo — Candidate Onboarding</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body class="onboarding-page">

<!-- Universal Suggestion Datalists -->
<datalist id="skills-suggestions">
  <option value="HTML">
  <option value="HTML5">
  <option value="CSS">
  <option value="CSS3">
  <option value="JavaScript">
  <option value="TypeScript">
  <option value="Python">
  <option value="Java">
  <option value="C++">
  <option value="C#">
  <option value="C">
  <option value="Go">
  <option value="Rust">
  <option value="Ruby">
  <option value="PHP">
  <option value="Haskell">
  <option value="Hibernate">
  <option value="Hadoop">
  <option value="SQL">
  <option value="PostgreSQL">
  <option value="MySQL">
  <option value="MongoDB">
  <option value="SQLite">
  <option value="Redis">
  <option value="React">
  <option value="Next.js">
  <option value="Vue.js">
  <option value="Angular">
  <option value="Node.js">
  <option value="Express">
  <option value="Django">
  <option value="Flask">
  <option value="FastAPI">
  <option value="Spring Boot">
  <option value="Docker">
  <option value="Kubernetes">
  <option value="AWS">
  <option value="Azure">
  <option value="GCP">
  <option value="Linux">
  <option value="Git">
  <option value="GitHub">
  <option value="CI/CD">
  <option value="GraphQL">
  <option value="REST APIs">
  <option value="Microservices">
  <option value="Playwright">
  <option value="Selenium">
  <option value="PyTorch">
  <option value="TensorFlow">
  <option value="TailwindCSS">
  <option value="Bootstrap">
</datalist>

<datalist id="tech-suggestions">
  <option value="Docker">
  <option value="Kubernetes">
  <option value="AWS">
  <option value="GCP">
  <option value="Azure">
  <option value="PostgreSQL">
  <option value="MongoDB">
  <option value="Redis">
  <option value="Playwright">
  <option value="Selenium">
  <option value="React">
  <option value="Next.js">
  <option value="FastAPI">
  <option value="Django">
  <option value="Flask">
  <option value="Node.js">
  <option value="Spring Boot">
  <option value="PyTorch">
  <option value="TensorFlow">
  <option value="Linux">
  <option value="Git">
  <option value="GitHub Actions">
  <option value="Terraform">
  <option value="Nginx">
  <option value="Kafka">
  <option value="RabbitMQ">
  <option value="TailwindCSS">
</datalist>

<datalist id="college-suggestions">
  <option value="Harvard University">
  <option value="Stanford University">
  <option value="Massachusetts Institute of Technology (MIT)">
  <option value="University of California, Berkeley">
  <option value="Carnegie Mellon University">
  <option value="Princeton University">
  <option value="Columbia University">
  <option value="University of Oxford">
  <option value="University of Cambridge">
  <option value="University of Toronto">
  <option value="University of Waterloo">
  <option value="IIT Bombay">
  <option value="IIT Delhi">
  <option value="IIT Madras">
  <option value="IIT Kanpur">
  <option value="IIT Kharagpur">
  <option value="IIT Roorkee">
  <option value="BITS Pilani">
  <option value="Delhi University">
  <option value="Anna University">
  <option value="National University of Singapore (NUS)">
  <option value="Georgia Institute of Technology">
  <option value="University of California, Los Angeles (UCLA)">
  <option value="University of Washington">
  <option value="Purdue University">
  <option value="Texas A&M University">
  <option value="University of Michigan">
  <option value="University of Illinois Urbana-Champaign">
</datalist>

<datalist id="college-loc-suggestions">
  <option value="San Francisco, CA">
  <option value="New York, NY">
  <option value="Boston, MA">
  <option value="Cambridge, MA">
  <option value="Seattle, WA">
  <option value="Austin, TX">
  <option value="Chicago, IL">
  <option value="Los Angeles, CA">
  <option value="London, UK">
  <option value="Toronto, Canada">
  <option value="Berlin, Germany">
  <option value="Bangalore, India">
  <option value="New Delhi, India">
  <option value="Mumbai, India">
  <option value="Hyderabad, India">
  <option value="Pune, India">
  <option value="Chennai, India">
  <option value="Singapore">
  <option value="Sydney, Australia">
  <option value="Tokyo, Japan">
</datalist>

<datalist id="degree-suggestions">
  <option value="B.S. in Computer Science">
  <option value="B.Tech in Computer Science & Engineering">
  <option value="B.S. in Software Engineering">
  <option value="B.Tech in Information Technology">
  <option value="B.E. in Computer Science">
  <option value="M.S. in Computer Science">
  <option value="Master of Computer Applications (MCA)">
  <option value="M.Tech in Computer Science">
  <option value="B.S. in Data Science">
  <option value="B.S. in Electrical & Computer Engineering">
  <option value="Bachelor of Science (B.Sc)">
  <option value="Master of Science (M.Sc)">
  <option value="Associate Degree in Computer Science">
  <option value="High School Diploma">
</datalist>

<datalist id="role-suggestions">
  <option value="Software Engineer">
  <option value="Backend Engineer">
  <option value="Frontend Engineer">
  <option value="Full Stack Developer">
  <option value="DevOps Engineer">
  <option value="Cloud Engineer">
  <option value="Data Engineer">
  <option value="Machine Learning Engineer">
  <option value="AI Engineer">
  <option value="Mobile Developer (iOS/Android)">
  <option value="QA Automation Engineer">
  <option value="Systems Engineer">
  <option value="Security Engineer">
  <option value="Site Reliability Engineer (SRE)">
  <option value="Software Engineering Intern">
  <option value="Junior Software Engineer">
</datalist>

<datalist id="city-suggestions">
  <option value="Remote">
  <option value="San Francisco, CA">
  <option value="New York, NY">
  <option value="Seattle, WA">
  <option value="Austin, TX">
  <option value="Boston, MA">
  <option value="Chicago, IL">
  <option value="London, UK">
  <option value="Toronto, Canada">
  <option value="Bangalore, India">
  <option value="New Delhi, India">
  <option value="Mumbai, India">
  <option value="Hyderabad, India">
  <option value="Pune, India">
</datalist>

<datalist id="exp-suggestions">
  <option value="0">
  <option value="1">
  <option value="2">
  <option value="3">
  <option value="4">
  <option value="5">
  <option value="6">
  <option value="8">
  <option value="10">
</datalist>

<datalist id="grad-year-suggestions">
  <option value="2027">
  <option value="2026">
  <option value="2025">
  <option value="2024">
  <option value="2023">
  <option value="2022">
  <option value="2021">
  <option value="2020">
</datalist>

<datalist id="country-suggestions">
  <option value="United States">
  <option value="India">
  <option value="United Kingdom">
  <option value="Canada">
  <option value="Germany">
  <option value="Australia">
  <option value="Singapore">
  <option value="Netherlands">
  <option value="France">
  <option value="Switzerland">
  <option value="Ireland">
  <option value="Japan">
  <option value="Sweden">
  <option value="Spain">
  <option value="United Arab Emirates">
</datalist>

<div class="onboarding-container">
  <div class="onboarding-card">
    <div class="onboarding-brand">
      <a href="/" class="nav-logo" aria-label="Applivo Home" style="font-family:var(--font-heading);font-weight:800;letter-spacing:0.04em;">
        <span class="logo-text">APPL<em>IV</em>O</span>
      </a>
      <span class="onboarding-badge"><span class="cockpit-pulse"></span> Profile Setup</span>
    </div>

    <div class="onboarding-header">
      <h1 class="onboarding-title">Let's build your job autopilot.</h1>
      <p class="onboarding-subtitle">Choose whether to auto-fill instantly from your resume or fill details manually. Applivo uses this profile to match and apply to roles automatically.</p>
    </div>

    {skip_banner}

    <!-- Choice Before Form: Auto-Fill with Resume OR Fill Manually -->
    <div class="onboarding-mode-switch">
      <div class="onboarding-mode-btn {'active' if mode != 'manual' else ''}" id="mode-resume-btn" onclick="switchOnboardingMode('resume')">
        <span class="onboarding-mode-title"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:middle;margin-right:8px;"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline></svg>Auto-Fill with Resume</span>
        <span class="onboarding-mode-desc">Upload your PDF resume to extract and auto-populate all profile fields automatically.</span>
      </div>
      <div class="onboarding-mode-btn {'active' if mode == 'manual' else ''}" id="mode-manual-btn" onclick="switchOnboardingMode('manual')">
        <span class="onboarding-mode-title"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:middle;margin-right:8px;"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>Fill Details Manually</span>
        <span class="onboarding-mode-desc">Enter your personal, educational, project, and preference details step-by-step.</span>
      </div>
    </div>

    <!-- Resume Upload Dropzone -->
    <div id="resume-upload-wrapper" style="{'display:none;' if mode == 'manual' else 'display:block;'}">
      <div class="onboarding-dropzone" id="resume-dropzone" onclick="document.getElementById('resume-file-input').click()">
        <span class="onboarding-dropzone-icon"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg></span>
        <h4 class="onboarding-dropzone-title">Drop your resume PDF here or click to browse</h4>
        <p class="onboarding-dropzone-sub">Supports PDF. Automatically fills your name, college, skills, links, and experience.</p>
        <input type="file" id="resume-file-input" accept=".pdf" style="display:none;" onchange="handleResumeFileSelect(this.files)">
      </div>
      <div id="resume-upload-status" style="display:none;margin-bottom:16px;"></div>
      {resume_card_display}
    </div>

    <!-- Step Progress Bar -->
    <div class="onboarding-stepper-wrap" aria-label="Onboarding Progress">
      <div class="stepper-header">
        <span class="stepper-label">PROFILE COMPLETION PROGRESS</span>
        <span class="stepper-percent" id="stepper-percent-label">Step 1 of 6 • 17% completed</span>
      </div>
      <div class="stepper-track">
        <div class="stepper-bar" id="stepper-bar" style="width: 17%;"></div>
      </div>
      <div class="stepper-steps">
        <div class="stepper-step active" id="step-btn-1" onclick="jumpToSection('section-identity', 1)">
          <span class="step-num">1</span> <span>Identity</span>
        </div>
        <div class="stepper-step" id="step-btn-2" onclick="jumpToSection('section-education', 2)">
          <span class="step-num">2</span> <span>Education</span>
        </div>
        <div class="stepper-step" id="step-btn-3" onclick="jumpToSection('section-experience', 3)">
          <span class="step-num">3</span> <span>Experience</span>
        </div>
        <div class="stepper-step" id="step-btn-4" onclick="jumpToSection('projects-section', 4)">
          <span class="step-num">4</span> <span>Projects</span>
        </div>
        <div class="stepper-step" id="step-btn-5" onclick="jumpToSection('section-skills', 5)">
          <span class="step-num">5</span> <span>Skills</span>
        </div>
        <div class="stepper-step" id="step-btn-6" onclick="jumpToSection('section-preferences', 6)">
          <span class="step-num">6</span> <span>Preferences</span>
        </div>
      </div>
    </div>

    <!-- Accessible Error Summary Block -->
    <div id="form-error-summary" class="onboarding-error-summary" style="display:none;" role="alert" aria-live="assertive" tabindex="-1">
      <div class="error-summary-header">
        <svg class="error-summary-icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
        <h4 class="error-summary-title">There is a problem with your submission</h4>
      </div>
      <p class="error-summary-lead">Please review and correct the errors highlighted below:</p>
      <ul class="error-summary-list" id="error-summary-list"></ul>
    </div>

    <div id="form-error" style="display:none;"></div>

    <form id="onboarding-form" onsubmit="handleOnboardingSubmit(event); return false;" novalidate style="margin-top:20px;">
      <!-- 1. Identity & Contact -->
      <div class="onboarding-section" id="section-identity">
        <h3 class="onboarding-section-title">1. Identity & Contact Details</h3>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="first_name">First Name <span class="req">*</span></label>
            <input type="text" id="first_name" name="first_name" class="onboarding-input" value="{first_name}" required placeholder="e.g. Jane">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="last_name">Last Name <span class="req">*</span></label>
            <input type="text" id="last_name" name="last_name" class="onboarding-input" value="{last_name}" required placeholder="e.g. Doe">
          </div>
        </div>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="email">Email Address <span class="req">*</span></label>
            <input type="email" id="email" name="email" class="onboarding-input" value="{email}" required placeholder="jane@example.com">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="phone">Phone Number</label>
            <input type="tel" id="phone" name="phone" class="onboarding-input" value="{phone}" placeholder="+1 (555) 000-0000">
          </div>
        </div>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="location">Current Location</label>
            <input type="text" id="location" name="location" class="onboarding-input" list="city-suggestions" value="{location}" placeholder="City, State / Region (e.g. San Francisco, CA)">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="country">Country</label>
            <input type="text" id="country" name="country" class="onboarding-input" list="country-suggestions" value="{country}" placeholder="e.g. United States, India, Canada">
          </div>
        </div>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="linkedin_url">LinkedIn Profile / ID</label>
            <input type="text" id="linkedin_url" name="linkedin_url" class="onboarding-input" value="{linkedin_url}" placeholder="https://linkedin.com/in/username">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="github_url">GitHub Profile / ID</label>
            <input type="text" id="github_url" name="github_url" class="onboarding-input" value="{github_url}" placeholder="https://github.com/username">
          </div>
        </div>
        <div class="onboarding-field">
          <label class="onboarding-label" for="portfolio_url">Portfolio Website / Link</label>
          <input type="text" id="portfolio_url" name="portfolio_url" class="onboarding-input" value="{portfolio_url}" placeholder="https://yourportfolio.dev">
        </div>
      </div>

      <!-- 2. Education & College (Separated from Experience) -->
      <div class="onboarding-section" id="section-education">
        <h3 class="onboarding-section-title">2. Education & College</h3>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="college">College / University Name</label>
            <input type="text" id="college" name="college" class="onboarding-input" list="college-suggestions" value="{college}" placeholder="e.g. Stanford University, IIT Delhi">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="college_location">College Location</label>
            <input type="text" id="college_location" name="college_location" class="onboarding-input" list="college-loc-suggestions" value="{college_location}" placeholder="e.g. Stanford, CA or New Delhi, India">
          </div>
        </div>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="education">Degree / Program of Study</label>
            <input type="text" id="education" name="education" class="onboarding-input" list="degree-suggestions" value="{education}" placeholder="e.g. B.Tech in Computer Science">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="graduation_year">Graduation / Passing Year</label>
            <input type="text" id="graduation_year" name="graduation_year" class="onboarding-input" list="grad-year-suggestions" value="{grad_year}" placeholder="e.g. 2024">
          </div>
        </div>
      </div>

      <!-- 3. Professional Experience -->
      <div class="onboarding-section" id="section-experience">
        <h3 class="onboarding-section-title">3. Professional Experience</h3>
        <label class="onboarding-toggle-box">
          <input type="checkbox" id="no_experience_toggle" onchange="toggleExperienceMode(this.checked)" {"checked" if not has_exp else ""}>
          <div class="onboarding-toggle-text">
            <span class="onboarding-toggle-title">I don't have professional experience (Fresher / Student)</span>
            <span class="onboarding-toggle-desc">Check this to skip corporate experience and highlight your technical projects, GitHub, and LinkedIn instead.</span>
          </div>
        </label>

        <div id="experience-fields" style="{'display:none;' if not has_exp else 'display:block;'}">
          <div class="onboarding-grid">
            <div class="onboarding-field">
              <label class="onboarding-label" for="experience_years">Years of Professional Experience</label>
              <input type="number" id="experience_years" name="experience_years" class="onboarding-input" list="exp-suggestions" value="{exp_str}" min="0" max="50" placeholder="e.g. 2">
            </div>
            <div class="onboarding-field">
              <label class="onboarding-label" for="experience_role">Recent Role / Title</label>
              <input type="text" id="experience_role" name="experience_role" class="onboarding-input" list="role-suggestions" value="{profile.get('experience_role', '')}" placeholder="e.g. Software Engineer">
            </div>
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="experience_details">Experience Summary</label>
            <textarea id="experience_details" name="experience_details" rows="2" class="onboarding-textarea" placeholder="Highlight key responsibilities, production impact, or past companies...">{exp_details}</textarea>
          </div>
        </div>
      </div>

      <!-- 4. Projects & Portfolio Section (Primary for Freshers) -->
      <div class="onboarding-section" id="projects-section">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;">
          <h3 class="onboarding-section-title" style="margin-bottom:0;">4. Projects & Technical Portfolio</h3>
          <span class="type-pill" id="fresher-badge" style="background:rgba(79,125,90,0.15);color:var(--success);{'display:inline-block;' if not has_exp else 'display:none;'}">Essential for Freshers</span>
        </div>
        <p class="onboarding-hint" style="margin-bottom:14px;">Detail your key projects, GitHub repositories, and live demos for hiring managers.</p>
        
        <div id="project-items-container">
          <!-- Populated dynamically via initial_projects_json or addProjectItem -->
        </div>

        <button type="button" class="btn-secondary btn-sm" onclick="addProjectItem()" style="display:inline-flex;align-items:center;gap:6px;margin-top:6px;">
          <span style="font-weight:700;font-size:1.1rem;line-height:1;">＋</span> Add More Project
        </button>
      </div>

      <!-- 5. Skills & Technologies -->
      <div class="onboarding-section" id="section-skills">
        <h3 class="onboarding-section-title">5. Skills & Technologies</h3>
        <div class="onboarding-field">
          <label class="onboarding-label" for="skills">Key Skills (Type to see suggestions)</label>
          <input type="text" id="skills" name="skills" class="onboarding-input" list="skills-suggestions" value="{skills_str}" placeholder="e.g. HTML, Python, FastAPI, System Design, SQL">
          <span class="onboarding-hint">Comma-separated list of competencies. Autocomplete activates as you type.</span>
        </div>
        <div class="onboarding-field">
          <label class="onboarding-label" for="technologies">Technologies & Frameworks</label>
          <input type="text" id="technologies" name="technologies" class="onboarding-input" list="tech-suggestions" value="{tech_str}" placeholder="e.g. Docker, AWS, PostgreSQL, Redis, Playwright">
          <span class="onboarding-hint">Comma-separated tools, cloud providers, or libraries.</span>
        </div>
      </div>

      <!-- 6. Career & Search Preferences -->
      <div class="onboarding-section" id="section-preferences">
        <h3 class="onboarding-section-title">6. Career & Search Preferences</h3>
        <div class="onboarding-field">
          <label class="onboarding-label" for="preferred_roles">Target Job Roles</label>
          <input type="text" id="preferred_roles" name="preferred_roles" class="onboarding-input" list="role-suggestions" value="{roles_str}" placeholder="Software Engineer, Backend Engineer, Full Stack Developer">
          <span class="onboarding-hint">Comma-separated titles you are targeting.</span>
        </div>
        <div class="onboarding-grid">
          <div class="onboarding-field">
            <label class="onboarding-label" for="preferred_locations">Target Locations</label>
            <input type="text" id="preferred_locations" name="preferred_locations" class="onboarding-input" list="city-suggestions" value="{locs_str}" placeholder="Remote, San Francisco, New York">
          </div>
          <div class="onboarding-field">
            <label class="onboarding-label" for="employment_type">Employment Type</label>
            <select id="employment_type" name="employment_type" class="onboarding-select">
              <option value="full-time" {"selected" if emp_type == "full-time" else ""}>Full-time</option>
              <option value="internship" {"selected" if emp_type == "internship" else ""}>Internship</option>
              <option value="contract" {"selected" if emp_type == "contract" else ""}>Contract</option>
              <option value="part-time" {"selected" if emp_type == "part-time" else ""}>Part-time</option>
            </select>
          </div>
        </div>

        <!-- Multi-select Work Modes: Remote, Hybrid, Onsite (User can select all) -->
        <div class="onboarding-field">
          <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">
            <label class="onboarding-label">Work Mode Preference <span class="req">*</span></label>
            <button type="button" class="btn-select-all" onclick="toggleAllWorkModes()">Toggle / Select All</button>
          </div>
          <div class="workmode-group">
            <label class="workmode-chip {'active' if 'remote' in work_modes else ''}">
              <input type="checkbox" name="work_mode" value="remote" {"checked" if "remote" in work_modes else ""} onchange="this.parentElement.classList.toggle('active', this.checked)">
              <span>Remote</span>
            </label>
            <label class="workmode-chip {'active' if 'hybrid' in work_modes else ''}">
              <input type="checkbox" name="work_mode" value="hybrid" {"checked" if "hybrid" in work_modes else ""} onchange="this.parentElement.classList.toggle('active', this.checked)">
              <span>Hybrid</span>
            </label>
            <label class="workmode-chip {'active' if 'onsite' in work_modes else ''}">
              <input type="checkbox" name="work_mode" value="onsite" {"checked" if "onsite" in work_modes else ""} onchange="this.parentElement.classList.toggle('active', this.checked)">
              <span>On-Site</span>
            </label>
          </div>
          <span class="onboarding-hint">Select any or all work models you are open to.</span>
        </div>
      </div>

      <div class="onboarding-actions">
        <a href="/" class="btn-secondary" style="font-size:0.92rem;">← Back to Home</a>
        <button type="submit" id="submit-btn" class="btn-primary" style="padding:14px 28px;font-size:1rem;">
          Save & Launch Dashboard <span class="arrow">→</span>
        </button>
      </div>
    </form>
  </div>
</div>

<script>
let projectIndex = 0;

function autoExpandProjectDesc(el) {{
  if (!el) return;
  el.style.height = 'auto';
  el.style.height = Math.max(84, el.scrollHeight + 4) + 'px';
}}

function escapeHtml(str) {{
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}}

function addProjectItem(name, link, desc) {{
  projectIndex++;
  const container = document.getElementById('project-items-container');
  if (!container) return;

  name = name || '';
  link = link || '';
  desc = desc || '';

  const card = document.createElement('div');
  card.className = 'project-item-card';
  card.id = `project-item-${{projectIndex}}`;
  
  card.innerHTML = `
    <div class="project-item-header">
      <span class="project-item-num">Project #<span class="project-display-num"></span></span>
      <button type="button" class="btn-remove-project" onclick="removeProjectItem(this)" title="Remove project">✕ Remove</button>
    </div>
    <div class="onboarding-grid" style="margin-bottom:12px;">
      <div class="onboarding-field">
        <label class="onboarding-label">Project Name <span class="req">*</span></label>
        <input type="text" class="onboarding-input project-name-input" placeholder="e.g. Job Autopilot" value="${{escapeHtml(name)}}">
      </div>
      <div class="onboarding-field">
        <label class="onboarding-label">Live Project Link <span class="onboarding-hint" style="display:inline;margin:0;">(optional)</span></label>
        <input type="text" class="onboarding-input project-link-input" placeholder="e.g. https://myproject.live or repo demo" value="${{escapeHtml(link)}}">
      </div>
    </div>
    <div class="onboarding-field" style="margin-bottom:0;">
      <label class="onboarding-label">Project Description <span class="req">*</span></label>
      <textarea class="onboarding-textarea project-desc-input" rows="3" placeholder="Describe features, technologies used, and project impact..." oninput="autoExpandProjectDesc(this)">${{escapeHtml(desc)}}</textarea>
    </div>
  `;

  container.appendChild(card);
  const textarea = card.querySelector('textarea');
  if (textarea) {{
    autoExpandProjectDesc(textarea);
  }}
  renumberProjects();
}}

function removeProjectItem(btn) {{
  const card = btn.closest('.project-item-card');
  if (!card) return;
  const container = document.getElementById('project-items-container');
  if (container.querySelectorAll('.project-item-card').length <= 1) {{
    card.querySelectorAll('input, textarea').forEach(i => i.value = '');
    return;
  }}
  card.remove();
  renumberProjects();
}}

function renumberProjects() {{
  const container = document.getElementById('project-items-container');
  if (!container) return;
  const cards = container.querySelectorAll('.project-item-card');
  cards.forEach((card, idx) => {{
    const numSpan = card.querySelector('.project-display-num');
    if (numSpan) numSpan.textContent = idx + 1;
  }});
}}

function renderProjectCards(list) {{
  const container = document.getElementById('project-items-container');
  if (!container) return;
  container.innerHTML = '';
  if (Array.isArray(list) && list.length > 0) {{
    list.forEach(p => addProjectItem(p.name || '', p.link || '', p.desc || p.description || ''));
  }} else {{
    addProjectItem('', '', '');
  }}
}}

(function initProjects() {{
  const rawProjects = {initial_projects_json};
  renderProjectCards(rawProjects);
}})();

function switchOnboardingMode(mode) {{
  const resumeBtn = document.getElementById('mode-resume-btn');
  const manualBtn = document.getElementById('mode-manual-btn');
  const uploadWrapper = document.getElementById('resume-upload-wrapper');

  if (mode === 'resume') {{
    resumeBtn.classList.add('active');
    manualBtn.classList.remove('active');
    uploadWrapper.style.display = 'block';
  }} else {{
    manualBtn.classList.add('active');
    resumeBtn.classList.remove('active');
    uploadWrapper.style.display = 'none';
  }}
}}

function toggleExperienceMode(isNoExperience) {{
  const expFields = document.getElementById('experience-fields');
  const fresherBadge = document.getElementById('fresher-badge');
  const expYearsInput = document.getElementById('experience_years');

  if (isNoExperience) {{
    expFields.style.display = 'none';
    fresherBadge.style.display = 'inline-block';
    expYearsInput.value = '0';
  }} else {{
    expFields.style.display = 'block';
    fresherBadge.style.display = 'none';
    if (expYearsInput.value === '0') {{
      expYearsInput.value = '';
    }}
  }}
}}

function toggleAllWorkModes() {{
  const cbs = document.querySelectorAll('input[name="work_mode"]');
  const allChecked = Array.from(cbs).every(cb => cb.checked);
  cbs.forEach(cb => {{
    cb.checked = !allChecked;
    cb.parentElement.classList.toggle('active', cb.checked);
  }});
}}

// Drag & drop resume handling
const dropzone = document.getElementById('resume-dropzone');
if (dropzone) {{
  ['dragenter', 'dragover'].forEach(eventName => {{
    dropzone.addEventListener(eventName, (e) => {{
      e.preventDefault();
      dropzone.classList.add('dragover');
    }}, false);
  }});
  ['dragleave', 'drop'].forEach(eventName => {{
    dropzone.addEventListener(eventName, (e) => {{
      e.preventDefault();
      dropzone.classList.remove('dragover');
    }}, false);
  }});
  dropzone.addEventListener('drop', (e) => {{
    const dt = e.dataTransfer;
    if (dt && dt.files && dt.files.length) {{
      handleResumeFileSelect(dt.files);
    }}
  }}, false);
}}

function handleResumeFileSelect(files) {{
  if (!files || !files.length) return;
  const file = files[0];
  if (!file.name.toLowerCase().endsWith('.pdf')) {{
    alert('Please upload a PDF format resume.');
    return;
  }}
  uploadResumeFile(file);
}}

async function uploadResumeFile(file) {{
  const statusBox = document.getElementById('resume-upload-status');
  statusBox.style.display = 'block';
  statusBox.innerHTML = '<div style="background:rgba(232,93,36,0.1);padding:12px;border-radius:6px;color:var(--accent);font-weight:600;">🔄 Uploading and analyzing resume... Please wait.</div>';

  const formData = new FormData();
  formData.append('file', file);

  try {{
    const res = await fetch('/api/upload-resume', {{
      method: 'POST',
      body: formData
    }});
    const data = await res.json();
    if (res.ok && data.status === 'ok') {{
      statusBox.innerHTML = '<div style="background:rgba(79,125,90,0.15);padding:12px;border-radius:6px;color:var(--success);font-weight:600;">✅ Resume uploaded & parsed! Fields have been auto-filled below.</div>';
      
      const p = data.parsed || {{}};
      if (p.first_name) document.getElementById('first_name').value = p.first_name;
      if (p.last_name) document.getElementById('last_name').value = p.last_name;
      if (p.email) document.getElementById('email').value = p.email;
      if (p.phone) document.getElementById('phone').value = p.phone;
      if (p.location) document.getElementById('location').value = p.location;
      if (p.linkedin_url) document.getElementById('linkedin_url').value = p.linkedin_url;
      if (p.github_url) document.getElementById('github_url').value = p.github_url;
      if (p.portfolio_url) document.getElementById('portfolio_url').value = p.portfolio_url;
      if (p.college) document.getElementById('college').value = p.college;
      if (p.college_location) document.getElementById('college_location').value = p.college_location;
      if (p.education) document.getElementById('education').value = p.education;
      if (p.graduation_year) document.getElementById('graduation_year').value = p.graduation_year;
      
      if (p.has_experience === false || p.experience_years === 0) {{
        document.getElementById('no_experience_toggle').checked = true;
        toggleExperienceMode(true);
      }} else {{
        document.getElementById('no_experience_toggle').checked = false;
        toggleExperienceMode(false);
        if (p.experience_years !== undefined && p.experience_years !== null) {{
          document.getElementById('experience_years').value = p.experience_years;
        }}
      }}
      if (p.experience_details) document.getElementById('experience_details').value = p.experience_details;
      if (p.project_list && p.project_list.length) {{
        renderProjectCards(p.project_list);
      }} else if (p.projects) {{
        renderProjectCards([{{ name: 'Featured Project', link: '', desc: p.projects }}]);
      }}
      if (p.skills && p.skills.length) document.getElementById('skills').value = Array.isArray(p.skills) ? p.skills.join(', ') : p.skills;
      if (p.technologies && p.technologies.length) document.getElementById('technologies').value = Array.isArray(p.technologies) ? p.technologies.join(', ') : p.technologies;
      if (p.preferred_roles && p.preferred_roles.length) document.getElementById('preferred_roles').value = Array.isArray(p.preferred_roles) ? p.preferred_roles.join(', ') : p.preferred_roles;
      if (p.preferred_locations && p.preferred_locations.length) document.getElementById('preferred_locations').value = Array.isArray(p.preferred_locations) ? p.preferred_locations.join(', ') : p.preferred_locations;

      if (data.filename) {{
        let card = document.getElementById('attached-resume-card');
        if (card) {{
          card.style.display = 'flex';
          card.className = 'onboarding-resume-box';
          card.innerHTML = `
            <span style="font-size:1.6rem;">📄</span>
            <div style="flex:1;">
              <strong>${{data.filename}}</strong>
              <p class="onboarding-hint" style="margin:2px 0 0;">Uploaded and active for automated form submission.</p>
            </div>
            <div style="display:flex;gap:8px;align-items:center;">
              <span class="type-pill" style="background:rgba(79,125,90,0.15);color:var(--success);">Attached</span>
              <button type="button" class="btn-secondary btn-sm" onclick="deleteResume()" style="color:var(--accent);border-color:var(--accent);padding:4px 10px;font-size:0.8rem;">Delete Resume</button>
            </div>
          `;
        }}
      }}
    }} else {{
      statusBox.innerHTML = `<div style="background:rgba(232,93,36,0.1);padding:12px;border-radius:6px;color:var(--accent);">❌ ${{data.detail || 'Failed to upload/parse resume.'}}</div>`;
    }}
  }} catch (err) {{
    statusBox.innerHTML = '<div style="background:rgba(232,93,36,0.1);padding:12px;border-radius:6px;color:var(--accent);">❌ Network error uploading resume.</div>';
  }}
}}

async function deleteResume() {{
  if (!confirm('Are you sure you want to delete this resume?')) return;
  try {{
    const res = await fetch('/api/delete-resume', {{ method: 'POST' }});
    const data = await res.json();
    if (res.ok) {{
      const card = document.getElementById('attached-resume-card');
      if (card) card.style.display = 'none';
      const statusBox = document.getElementById('resume-upload-status');
      if (statusBox) {{
        statusBox.style.display = 'block';
        statusBox.innerHTML = '<div style="background:rgba(79,125,90,0.15);padding:10px;border-radius:6px;color:var(--success);">Resume removed successfully.</div>';
      }}
    }}
  }} catch (err) {{
    alert('Error deleting resume.');
  }}
}}

function jumpToSection(sectionId, stepNum) {{
  const el = document.getElementById(sectionId);
  if (el) {{
    el.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
    updateStepper(stepNum);
  }}
}}

function updateStepper(stepNum) {{
  const pct = Math.min(100, Math.round((stepNum / 6) * 100));
  const bar = document.getElementById('stepper-bar');
  const lbl = document.getElementById('stepper-percent-label');
  if (bar) bar.style.width = pct + '%';
  if (lbl) lbl.textContent = `Step ${{stepNum}} of 6 • ${{pct}}% completed`;
  for (let i = 1; i <= 6; i++) {{
    const btn = document.getElementById(`step-btn-${{i}}`);
    if (btn) {{
      if (i < stepNum) {{
        btn.className = 'stepper-step completed';
      }} else if (i === stepNum) {{
        btn.className = 'stepper-step active';
      }} else {{
        btn.className = 'stepper-step';
      }}
    }}
  }}
}}

function showAccessibleErrors(errors) {{
  const summary = document.getElementById('form-error-summary');
  const list = document.getElementById('error-summary-list');
  if (!summary || !list) return;
  list.innerHTML = errors.map(err => `
    <li style="margin-bottom:4px;">
      <a href="#${{err.id}}" onclick="focusErrorField('${{err.id}}');return false;" style="color:#B91C1C;font-weight:600;text-decoration:underline;">
        ${{escapeHtml(err.msg)}}
      </a>
    </li>
  `).join('');
  summary.style.display = 'block';
  summary.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  summary.focus();
}}

function focusErrorField(id) {{
  const el = document.getElementById(id);
  if (el) {{
    el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
    el.focus();
    el.style.borderColor = '#DC2626';
    setTimeout(() => {{ el.style.borderColor = ''; }}, 2500);
  }}
}}

(function setupStepperObserver() {{
  const sections = ['section-identity', 'section-education', 'section-experience', 'projects-section', 'section-skills', 'section-preferences'];
  sections.forEach((secId, idx) => {{
    const el = document.getElementById(secId);
    if (el) {{
      el.addEventListener('focusin', () => updateStepper(idx + 1));
    }}
  }});
}})();

async function handleOnboardingSubmit(e) {{
  e.preventDefault();
  const summary = document.getElementById('form-error-summary');
  if (summary) summary.style.display = 'none';
  const errBox = document.getElementById('form-error');
  if (errBox) errBox.style.display = 'none';

  const first_name = document.getElementById('first_name').value.trim();
  const last_name = document.getElementById('last_name').value.trim();
  const email = document.getElementById('email').value.trim();
  const phone = document.getElementById('phone').value.trim();
  const location = document.getElementById('location').value.trim();
  const country = (document.getElementById('country') ? document.getElementById('country').value : '').trim();
  const linkedin_url = document.getElementById('linkedin_url').value.trim();
  const github_url = document.getElementById('github_url').value.trim();
  const portfolio_url = document.getElementById('portfolio_url').value.trim();

  const college = document.getElementById('college').value.trim();
  const college_location = document.getElementById('college_location').value.trim();
  const education = document.getElementById('education').value.trim();
  const graduation_year = document.getElementById('graduation_year').value.trim();

  const noExp = document.getElementById('no_experience_toggle').checked;
  const has_experience = !noExp;
  const experience_years = has_experience && document.getElementById('experience_years').value ? parseInt(document.getElementById('experience_years').value, 10) : 0;
  const experience_details = has_experience ? (document.getElementById('experience_details').value.trim() || document.getElementById('experience_role').value.trim()) : '';

  const projectCards = document.querySelectorAll('#project-items-container .project-item-card');
  const project_list = [];
  projectCards.forEach(card => {{
    const name = (card.querySelector('.project-name-input') ? card.querySelector('.project-name-input').value : '').trim();
    const link = (card.querySelector('.project-link-input') ? card.querySelector('.project-link-input').value : '').trim();
    const desc = (card.querySelector('.project-desc-input') ? card.querySelector('.project-desc-input').value : '').trim();
    if (name || desc || link) {{
      project_list.push({{ name, link, desc }});
    }}
  }});

  const projects = project_list.map(p => {{
    let s = p.name || 'Project';
    if (p.link) s += ` (${{p.link}})`;
    if (p.desc) s += `: ${{p.desc}}`;
    return s;
  }}).join('\\n\\n');

  const skills = document.getElementById('skills').value.split(',').map(s => s.trim()).filter(Boolean);
  const technologies = document.getElementById('technologies').value.split(',').map(s => s.trim()).filter(Boolean);

  const preferred_roles = document.getElementById('preferred_roles').value.split(',').map(s => s.trim()).filter(Boolean);
  const preferred_locations = document.getElementById('preferred_locations').value.split(',').map(s => s.trim()).filter(Boolean);

  const work_modes = Array.from(document.querySelectorAll('input[name="work_mode"]:checked')).map(cb => cb.value);
  if (work_modes.length === 0) {{
    work_modes.push('remote');
  }}
  const employment_type = document.getElementById('employment_type').value;

  const errors = [];
  if (!first_name) errors.push({{ id: 'first_name', msg: 'First name is required.' }});
  if (!last_name) errors.push({{ id: 'last_name', msg: 'Last name is required.' }});
  if (!email) {{
    errors.push({{ id: 'email', msg: 'Email address is required.' }});
  }} else if (!email.includes('@') || !email.includes('.')) {{
    errors.push({{ id: 'email', msg: 'Please provide a valid email address (e.g. name@domain.com).' }});
  }}

  if (errors.length > 0) {{
    showAccessibleErrors(errors);
    return;
  }}

  const payload = {{
    first_name,
    last_name,
    email,
    phone,
    location,
    country,
    linkedin_url,
    github_url,
    portfolio_url,
    college,
    college_location,
    education,
    graduation_year,
    has_experience,
    experience_years,
    experience_details,
    projects,
    project_list,
    skills,
    technologies,
    preferred_roles,
    field_preferences: preferred_roles,
    preferred_locations,
    location_preferences: preferred_locations,
    work_modes,
    work_preference: work_modes.join(', '),
    employment_type
  }};

  const btn = document.getElementById('submit-btn');
  btn.disabled = true;
  btn.textContent = 'Saving...';

  try {{
    const res = await fetch('/api/onboarding', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify(payload)
    }});
    const data = await res.json();
    if (res.ok && data.status === 'ok') {{
      window.location.href = data.redirect || '/dashboard';
    }} else {{
      showAccessibleErrors([{{ id: 'onboarding-form', msg: data.detail || 'Failed to save profile. Please try again.' }}]);
      btn.disabled = false;
      btn.textContent = 'Save & Launch Dashboard →';
    }}
  }} catch (err) {{
    showAccessibleErrors([{{ id: 'onboarding-form', msg: 'Network error saving profile. Please check your connection.' }}]);
    btn.disabled = false;
    btn.textContent = 'Save & Launch Dashboard →';
  }}
}}
</script>

</body>
</html>"""


def _render_applications(page: int = 1, page_size: int = 25, status_filter: str = "ALL", bucket_filter: str = "all"):
    """Render applications page with status + location bucket tabs, collapsible reasons, screenshot modal, and inline actions."""
    init_db()
    status_key = (status_filter or "ALL").strip().upper()
    valid_filters = {"ALL", "PENDING", "SCORED", "APPLIED", "FAILED", "SKIPPED"}
    if status_key not in valid_filters:
        status_key = "ALL"

    bkey = (bucket_filter or "all").strip().lower()
    if bkey not in {"all", "india", "remote", "outside_india"}:
        bkey = "all"

    conds = []
    params = []
    status_cond_map = {
        "PENDING": "UPPER(a.status) = 'PENDING'",
        "SCORED": "UPPER(a.status) IN ('SCORED', 'QUEUED')",
        "APPLIED": "UPPER(a.status) = 'APPLIED'",
        "FAILED": "UPPER(a.status) IN ('FAILED', 'PERMANENT_FAIL')",
        "SKIPPED": "UPPER(a.status) IN ('SKIPPED', 'SKIPPED_NOT_INTERN')",
    }
    if status_key in status_cond_map:
        conds.append(status_cond_map[status_key])
    if bkey != "all":
        conds.append("COALESCE(j.location_bucket, 'outside_india') = ?")
        params.append(bkey)
    where_sql = ("WHERE " + " AND ".join(conds)) if conds else ""

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        stat_rows = conn.execute("SELECT UPPER(status) AS st, COUNT(*) AS cnt FROM applications GROUP BY UPPER(status)").fetchall()
        counts = {r["st"]: r["cnt"] for r in stat_rows}

        bucket_rows = conn.execute("""
            SELECT COALESCE(j.location_bucket, 'outside_india') AS lb, COUNT(*) AS cnt
            FROM applications a JOIN jobs j ON a.job_id = j.id
            GROUP BY COALESCE(j.location_bucket, 'outside_india')
        """).fetchall()
        b_counts = {r["lb"]: r["cnt"] for r in bucket_rows}

        total_all = sum(counts.values())
        pending_count = counts.get("PENDING", 0)
        scored_count = counts.get("SCORED", 0) + counts.get("QUEUED", 0)
        applied_count = counts.get("APPLIED", 0)
        failed_count = counts.get("FAILED", 0) + counts.get("PERMANENT_FAIL", 0)
        skipped_count = counts.get("SKIPPED", 0) + counts.get("SKIPPED_NOT_INTERN", 0)

        filtered_total = conn.execute(
            f"SELECT COUNT(*) FROM applications a JOIN jobs j ON a.job_id = j.id {where_sql}",
            tuple(params),
        ).fetchone()[0]

        total_pages = max(1, (filtered_total + page_size - 1) // page_size)
        page = min(max(1, page), total_pages)
        offset = (page - 1) * page_size

        apps = conn.execute(f"""
            SELECT a.id, a.status, a.score, a.pending_reason, a.cover_letter,
                   a.screenshot_path, a.retry_count, a.last_error,
                   j.company, j.title, j.source, j.url, j.location,
                   COALESCE(j.location_bucket, 'outside_india') AS location_bucket
            FROM applications a JOIN jobs j ON a.job_id = j.id
            {where_sql}
            ORDER BY
              CASE UPPER(a.status)
                WHEN 'PENDING' THEN 0
                WHEN 'FAILED' THEN 1
                WHEN 'PERMANENT_FAIL' THEN 1
                WHEN 'QUEUED' THEN 2
                WHEN 'SCORED' THEN 3
                WHEN 'APPLIED' THEN 4
                ELSE 5
              END,
              a.updated_at DESC
            LIMIT ? OFFSET ?
        """, (*params, page_size, offset)).fetchall()

    start_idx = offset + 1 if filtered_total > 0 else 0
    end_idx = min(offset + page_size, filtered_total)

    tabs = [
        ("ALL", "All", total_all),
        ("PENDING", "Pending", pending_count),
        ("SCORED", "Queued", scored_count),
        ("APPLIED", "Applied", applied_count),
        ("FAILED", "Failed", failed_count),
        ("SKIPPED", "Skipped", skipped_count),
    ]
    filter_buttons = "".join(
        f'<a href="?status={key}&bucket={bkey}&page=1" class="dash-filter-btn {"active" if status_key == key else ""} filter-tab" style="text-decoration:none;">'
        f'{label} <span class="tab-count-badge">{cnt}</span></a>'
        for key, label, cnt in tabs
    )
    bucket_tabs = [
        ("all", "All Locations", total_all),
        ("india", "India", b_counts.get("india", 0)),
        ("remote", "Remote", b_counts.get("remote", 0)),
        ("outside_india", "Outside India", b_counts.get("outside_india", 0)),
    ]
    bucket_buttons = "".join(
        f'<a href="?status={status_key}&bucket={bk}&page=1" class="dash-filter-btn {"active" if bkey == bk else ""}" style="text-decoration:none;">'
        f'{lbl} <span class="tab-count-badge">{cnt}</span></a>'
        for bk, lbl, cnt in bucket_tabs
    )
    filter_html = (
        f'<div class="dash-filter-bar">{filter_buttons}</div>'
        f'<div class="dash-filter-bar" style="margin-top:-8px;">{bucket_buttons}</div>'
    )

    cam_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>'
    alert_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'

    rows = ""
    for r in apps:
        status_raw = (r["status"] or "UNKNOWN").upper()
        badge = status_raw.lower()
        cname = html.escape(display_name(r["company"] or ""))
        title_raw = r["title"] or "Untitled Role"
        title_esc = html.escape(title_raw)
        job_url = html.escape(r["url"] or "#")
        source_esc = html.escape(r["source"] or "")

        score = r["score"]
        if score is not None:
            if score >= 7:
                score_badge = f'<span class="score-badge score-high">{score}/10</span>'
            elif score >= 4:
                score_badge = f'<span class="score-badge score-mid">{score}/10</span>'
            else:
                score_badge = f'<span class="score-badge score-low">{score}/10</span>'
        else:
            score_badge = '<span class="score-badge score-none">—</span>'

        reason = (r["pending_reason"] or r["last_error"] or "").strip()
        detail_parts = []
        if reason:
            reason_tag = reason.split(":", 1)[0].strip()
            reason_label = html.escape(reason_tag[:32] + ("…" if len(reason_tag) > 32 else ""))
            detail_parts.append(
                f'<details class="reason-details">'
                f'<summary class="reason-summary">{alert_svg} <span>{reason_label}</span></summary>'
                f'<div class="reason-body">{html.escape(reason)}</div>'
                f'</details>'
            )

        ss_html = ""
        if r["screenshot_path"]:
            ss_name = Path(r["screenshot_path"]).name
            if os.path.exists(r["screenshot_path"]) or (SCREENSHOTS_DIR / ss_name).exists():
                ss_title = html.escape(f"{display_name(r['company'] or '')} — {title_raw}", quote=True)
                ss_html = (
                    f'<button type="button" class="btn-ss-preview" '
                    f'onclick="openScreenshotModal(\'/screenshots/{html.escape(ss_name)}\', \'{ss_title}\')">'
                    f'{cam_svg} <span>Screenshot</span></button>'
                )

        cl_html = ""
        if r["cover_letter"]:
            cl_esc = html.escape(r["cover_letter"], quote=True)
            snippet = html.escape(r["cover_letter"][:42] + ("…" if len(r["cover_letter"]) > 42 else ""))
            cl_html = f'<span class="table-cover-snippet" title="{cl_esc}">Cover note: {snippet}</span>'

        if ss_html or cl_html:
            detail_parts.append(f'<div class="detail-media-row">{ss_html}{cl_html}</div>')

        if not detail_parts:
            fallback_notes = {
                "SCORED": "Scored & queued for auto-apply",
                "QUEUED": "Queued for auto-apply",
                "APPLIED": "Application submitted",
                "SKIPPED_NOT_INTERN": "Filtered (non-intern role)",
                "SKIPPED": "Skipped by candidate",
                "PENDING": "Awaiting manual review",
            }
            note = fallback_notes.get(status_raw, "Recorded")
            if r["retry_count"]:
                note += f" (retries: {r['retry_count']})"
            detail_parts.append(f'<span class="detail-muted-note">{note}</span>')

        details_html = f'<div class="detail-stack">{"".join(detail_parts)}</div>'

        if status_raw == "PENDING":
            action = f"""
            <div class="dash-action-group">
              <a href="{job_url}" target="_blank" class="btn-secondary">Form ↗</a>
              <button onclick="resolveApp('{r['id']}','APPLIED')" class="btn-action-apply">Mark Applied</button>
              <button onclick="resolveApp('{r['id']}','SKIPPED')" class="btn-action-skip">Skip</button>
            </div>
            """
        elif status_raw in ("FAILED", "PERMANENT_FAIL"):
            action = f"""
            <div class="dash-action-group">
              <button onclick="resolveApp('{r['id']}','QUEUED')" class="btn-action-retry">Retry</button>
              <button onclick="resolveApp('{r['id']}','SKIPPED')" class="btn-action-skip">Skip</button>
            </div>
            """
        elif status_raw in ("SCORED", "QUEUED"):
            action = f"""
            <div class="dash-action-group">
              <a href="{job_url}" target="_blank" class="btn-secondary">Open ↗</a>
              <button onclick="resolveApp('{r['id']}','APPLIED')" class="btn-action-apply">Mark Applied</button>
              <button onclick="resolveApp('{r['id']}','SKIPPED')" class="btn-action-skip">Skip</button>
            </div>
            """
        else:
            action = f"""
            <div class="dash-action-group">
              <a href="{job_url}" target="_blank" class="btn-secondary">View Job ↗</a>
            </div>
            """

        rows += f"""
        <tr data-status="{status_raw}">
          <td><strong>{cname}</strong> — <a href="{job_url}" target="_blank" class="table-link">{title_esc}</a><div class="text-muted text-sm" style="margin-top:3px;">{html.escape(r['location'] or '—')} {_bucket_badge(r['location_bucket'])}</div></td>
          <td><span class="source-tag">{source_esc}</span></td>
          <td>{score_badge}</td>
          <td><span class="status-badge {badge}">{status_raw}</span></td>
          <td>{details_html}</td>
          <td>{action}</td>
        </tr>
        """

    content = f"""
    <div class="dash-header-block">
      <h1 class="dash-page-title">Applications</h1>
      <p class="dash-page-subtitle">Track and manage your automated submissions, pending holds, and queue status.</p>
    </div>

    {filter_html}

    <div class="dash-card-section">
      <div class="dash-table-wrap">
        <table class="dash-table dash-table-striped">
          <thead>
            <tr><th>Company &amp; Title</th><th>Source</th><th>Score</th><th>Status</th><th>Details</th><th class="actions-wide">Action</th></tr>
          </thead>
          <tbody>
            {rows if rows else '<tr><td colspan="6" class="dash-empty-cell">No applications match this filter.</td></tr>'}
          </tbody>
        </table>
      </div>
      <div class="dash-pagination">
        <div class="pagination-info">Showing {start_idx}–{end_idx} of {filtered_total} applications</div>
        <div class="pagination-nav">
          <a href="?status={status_key}&bucket={bkey}&page={page-1}" class="pagination-btn {'disabled' if page <= 1 else ''}">← Previous</a>
          <span class="pagination-current">Page {page} of {total_pages}</span>
          <a href="?status={status_key}&bucket={bkey}&page={page+1}" class="pagination-btn {'disabled' if page >= total_pages else ''}">Next →</a>
        </div>
      </div>
    </div>
    """
    return _dashboard_page(content, active="applications")


def _format_social_link(url: str, label: str) -> str:
    """Format a social/portfolio URL as a clickable outbound link with SVG icon."""
    raw = (url or "").strip()
    if not raw:
        return '<span class="text-muted">—</span>'
    href = raw if raw.startswith(("http://", "https://")) else f"https://{raw}"
    icon_svg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>'
    return f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener noreferrer" class="profile-social-link">{icon_svg} <span>{html.escape(raw)}</span></a>'


def _render_tag_chips(items: list, empty_text: str = "—") -> str:
    """Render a list of strings as styled pill chips."""
    clean = [str(x).strip() for x in (items or []) if str(x).strip()]
    if not clean:
        return f'<span class="text-muted">{html.escape(empty_text)}</span>'
    chips = "".join(f'<span class="profile-tag-chip">{html.escape(item)}</span>' for item in clean)
    return f'<div class="profile-tag-list">{chips}</div>'


def _format_resume_summary(raw_text: str) -> str:
    """Break raw extracted resume text into readable lines/sections."""
    text = (raw_text or "").strip()
    if not text:
        return "No resume summary text extracted."
    import re
    for heading in ("EDUCATION", "EXPERIENCE", "PROJECTS", "SKILLS", "TECHNICAL SKILLS", "CERTIFICATIONS", "SUMMARY"):
        text = re.sub(rf"\s+({heading})\b", rf"\n\n\1", text)
    text = re.sub(r"\s*[•●▪]\s*", "\n• ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return html.escape(text.strip())


def _render_profile():
    """Render profile page with completion meter, tag chips, clickable links, structured projects, and resume actions."""
    profile = get_profile_from_db()
    if not profile:
        try:
            profile = load_profile_json()
        except FileNotFoundError:
            profile = {}

    first = (profile.get("first_name") or "").strip()
    last = (profile.get("last_name") or "").strip()
    full_name = f"{first} {last}".strip()

    raw_resume = (profile.get("resume_path") or "").strip()
    resume_exists = bool(raw_resume and Path(raw_resume).exists())
    resume_name = Path(raw_resume).name if raw_resume else "No resume uploaded"

    # Profile completion meter
    completion_checks = [
        bool(full_name),
        bool(profile.get("email")),
        bool(profile.get("phone")),
        bool(profile.get("location")),
        bool(profile.get("college") or profile.get("education")),
        bool(profile.get("skills")),
        bool(profile.get("preferred_roles") or profile.get("field_preferences")),
        bool(profile.get("linkedin_url") or profile.get("github_url")),
        resume_exists,
    ]
    completion_pct = int(round((sum(completion_checks) / len(completion_checks)) * 100))

    personal_fields = [
        ("Full Name", html.escape(full_name) if full_name else "—"),
        ("Email Address", html.escape(profile.get("email") or "") or "—"),
        ("Phone Number", html.escape(profile.get("phone") or "") or "—"),
        ("Location", html.escape(profile.get("location") or "") or "—"),
        ("LinkedIn", _format_social_link(profile.get("linkedin_url", ""), "LinkedIn")),
        ("GitHub", _format_social_link(profile.get("github_url", ""), "GitHub")),
        ("Portfolio", _format_social_link(profile.get("portfolio_url", ""), "Portfolio")),
    ]

    edu_fields = [
        ("College / University", html.escape(profile.get("college") or "") or "—"),
        ("College Location", html.escape(profile.get("college_location") or "") or "—"),
        ("Degree / Major", html.escape(profile.get("education") or "") or "—"),
        ("Graduation Year", html.escape(str(profile.get("graduation_year") or "")) or "—"),
    ]

    has_exp = profile.get("has_experience", True)
    exp_years = profile.get("experience_years")
    if exp_years == 0 and "has_experience" not in profile:
        has_exp = False
    exp_label = "Fresher / Student (No corporate experience)" if not has_exp else f"{exp_years or 0} years"

    # Structured projects
    project_list = profile.get("project_list") or []
    if project_list and isinstance(project_list, list):
        project_cards = ""
        for p in project_list:
            pname = html.escape(str(p.get("name") or "Project"))
            plink = (p.get("link") or "").strip()
            pdesc = html.escape(str(p.get("desc") or ""))
            link_html = _format_social_link(plink, "Repo") if plink else ""
            project_cards += f"""
            <div class="profile-project-card">
              <div class="profile-project-title"><span>{pname}</span>{link_html}</div>
              <div class="profile-project-desc">{pdesc or '—'}</div>
            </div>
            """
        projects_html = f'<div class="profile-project-list">{project_cards}</div>'
    else:
        raw_proj = (profile.get("projects") or "").strip()
        if raw_proj:
            blocks = [b.strip() for b in raw_proj.split("\n\n") if b.strip()]
            if len(blocks) == 1:
                blocks = [b.strip() for b in raw_proj.split("\n") if b.strip()]
            project_cards = "".join(
                f'<div class="profile-project-card"><div class="profile-project-desc">{html.escape(b)}</div></div>'
                for b in blocks
            )
            projects_html = f'<div class="profile-project-list">{project_cards}</div>'
        else:
            projects_html = '<span class="text-muted">—</span>'

    skills_html = _render_tag_chips(profile.get("skills", []))
    tech_html = _render_tag_chips(profile.get("technologies", []))

    raw_wm = profile.get("work_modes")
    if not raw_wm:
        single_wp = profile.get("work_preference", "remote")
        raw_wm = [m.strip().title() for m in single_wp.split(",") if m.strip()]
    else:
        raw_wm = [str(m).title() for m in raw_wm]

    roles_list = profile.get("preferred_roles", profile.get("field_preferences", [])) or ["Software Engineering"]
    locs_list = profile.get("preferred_locations", profile.get("location_preferences", [])) or ["Any / Remote"]
    auto_on = bool(profile.get("auto_mode", False))
    auto_badge = (
        '<span class="status-badge applied">Active</span>'
        if auto_on
        else '<span class="status-badge queued">Disabled</span>'
    )

    missing_required = []
    if not full_name:
        missing_required.append("Full Name")
    if not profile.get("email"):
        missing_required.append("Email Address")
    if not profile.get("phone"):
        missing_required.append("Phone Number")
    if not resume_exists:
        missing_required.append("Resume PDF")

    alert_svg = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E85D24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:2px;"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
    edit_svg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>'
    doc_svg = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>'

    warning_banner = ""
    if missing_required:
        fields_str = ", ".join(missing_required)
        warning_banner = f"""
    <div class="dash-warning-banner" style="background: rgba(232, 93, 36, 0.1); border: 1px solid var(--accent, #E85D24); border-radius: 8px; padding: 14px 18px; margin-bottom: 24px; display: flex; align-items: flex-start; gap: 12px;">
      {alert_svg}
      <div>
        <strong style="color: var(--accent, #E85D24); display: block; margin-bottom: 2px;">Profile Incomplete</strong>
        <span style="color: var(--text-primary, #151515); font-size: 0.88rem;">Missing required fields: <strong>{fields_str}</strong>. Please configure these fields to enable automated applications.</span>
      </div>
    </div>
    """

    personal_grid = "".join([f'<div class="profile-info-item"><span class="profile-info-label">{label}</span><span class="profile-info-val">{value}</span></div>' for label, value in personal_fields])
    edu_grid = "".join([f'<div class="profile-info-item"><span class="profile-info-label">{label}</span><span class="profile-info-val">{value}</span></div>' for label, value in edu_fields])

    resume_actions = (
        '<a href="/api/resume" target="_blank" class="btn-secondary btn-sm">View / Download PDF ↗</a>'
        if resume_exists
        else '<a href="/onboarding" class="btn-primary btn-sm">Upload Resume →</a>'
    )
    resume_formatted = _format_resume_summary(profile.get("resume_text", ""))

    content = f"""
    <div class="dash-header-block" style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:16px;">
      <div>
        <h1 class="dash-page-title">Candidate Profile</h1>
        <p class="dash-page-subtitle">Your career context, preferences, and verified materials used by Applivo.</p>
      </div>
      <a href="/onboarding" class="btn-primary btn-sm" style="display:inline-flex;align-items:center;gap:6px;">{edit_svg} <span>Edit Profile in Onboarding</span></a>
    </div>

    {warning_banner}

    <div class="profile-completion-card">
      <div class="profile-completion-header">
        <span>Profile Readiness</span>
        <span class="profile-completion-pct">Profile {completion_pct}% Complete</span>
      </div>
      <div class="profile-completion-track">
        <div class="profile-completion-fill" style="width: {completion_pct}%;"></div>
      </div>
    </div>

    <div class="settings-group">
      <h3 class="dash-section-title">Personal Information</h3>
      <div class="profile-info-grid">
        {personal_grid}
      </div>
    </div>

    <div class="settings-group">
      <h3 class="dash-section-title">Academics &amp; Education</h3>
      <div class="profile-info-grid">
        {edu_grid}
      </div>
    </div>

    <div class="settings-group">
      <h3 class="dash-section-title">Experience &amp; Technical Projects</h3>
      <div class="profile-info-grid">
        <div class="profile-info-item"><span class="profile-info-label">Experience Status</span><span class="profile-info-val">{html.escape(exp_label)}</span></div>
        <div class="profile-info-item"><span class="profile-info-label">Experience Summary</span><span class="profile-info-val">{html.escape(profile.get("experience_details") or "—")}</span></div>
        <div class="profile-info-item full-span"><span class="profile-info-label">Key Skills</span>{skills_html}</div>
        <div class="profile-info-item full-span"><span class="profile-info-label">Technologies</span>{tech_html}</div>
        <div class="profile-info-item full-span"><span class="profile-info-label">Featured Projects</span>{projects_html}</div>
      </div>
    </div>

    <div class="settings-group">
      <h3 class="dash-section-title">Application Preferences</h3>
      <div class="profile-info-grid">
        <div class="profile-info-item full-span"><span class="profile-info-label">Preferred Roles</span>{_render_tag_chips(roles_list)}</div>
        <div class="profile-info-item"><span class="profile-info-label">Preferred Locations</span>{_render_tag_chips(locs_list)}</div>
        <div class="profile-info-item"><span class="profile-info-label">Work Modes</span>{_render_tag_chips(raw_wm)}</div>
        <div class="profile-info-item"><span class="profile-info-label">Employment Type</span><span class="profile-info-val">{html.escape((profile.get("employment_type") or "Full-time").title())}</span></div>
        <div class="profile-info-item"><span class="profile-info-label">Daily Apply Limit</span><span class="profile-info-val">{profile.get('daily_apply_limit', 20)} per day</span></div>
        <div class="profile-info-item"><span class="profile-info-label">Autopilot Mode</span><span class="profile-info-val">{auto_badge}</span></div>
      </div>
    </div>

    <div class="settings-group">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:14px;">
        <h3 class="dash-section-title" style="margin-bottom:0;">Resume Document &amp; Summary</h3>
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="status-badge {'applied' if resume_exists else 'failed'}">{html.escape(resume_name)}</span>
          {resume_actions}
        </div>
      </div>
      <div class="resume-card" style="margin-bottom:12px;">
        <div class="resume-icon">{doc_svg}</div>
        <div class="resume-details">
          <div class="resume-name">{html.escape(resume_name)}</div>
          <div class="resume-status-row">
            <span class="status-badge {'applied' if resume_exists else 'failed'}">{'Ready' if resume_exists else 'Missing'}</span>
            <span class="resume-meta">Used for automated ATS uploads and custom question context</span>
          </div>
        </div>
      </div>
      <div class="profile-resume-formatted">{resume_formatted}</div>
    </div>
    """
    return _dashboard_page(content, active="profile")


def _render_settings():
    """Render interactive, persistent settings page."""
    profile = get_profile_from_db()
    if not profile:
        try:
            profile = load_profile_json()
        except FileNotFoundError:
            profile = {}

    daily_limit = int(profile.get("daily_apply_limit", 20) or 20)
    min_score = int(profile.get("min_match_score", 6) or 6)
    auto_mode = bool(profile.get("auto_mode", False))

    raw_resume = (profile.get("resume_path") or "").strip()
    resume_exists = bool(raw_resume and Path(raw_resume).exists())
    resume_name = Path(raw_resume).name if raw_resume else "No resume uploaded"
    resume_status = "Ready" if resume_exists else "Missing"
    badge_class = "applied" if resume_exists else "failed"

    target_companies = profile.get("target_companies", []) or []
    companies_json = html.escape(json.dumps(target_companies), quote=True)

    tg_token = bool(os.environ.get("TELEGRAM_BOT_TOKEN"))
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    tg_configured = bool(tg_token and tg_chat)
    tg_masked = f"•••{tg_chat[-4:]}" if len(tg_chat) >= 4 else ("Configured" if tg_chat else "Not set")

    doc_svg = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>'

    content = f"""
    <div class="dash-header-block">
      <h1 class="dash-page-title">Settings</h1>
      <p class="dash-page-subtitle">Configure autopilot automation, match thresholds, target boards, and alerts.</p>
    </div>

    <div class="settings-group">
      <h3>Automation Controls</h3>

      <div class="settings-field">
        <label for="auto-mode-toggle">Auto Apply</label>
        <div class="settings-toggle-container">
          <button type="button" id="auto-mode-toggle" role="switch" aria-checked="{'true' if auto_mode else 'false'}"
                  class="toggle-switch toggle-switch-btn {'active' if auto_mode else ''}"
                  onclick="toggleAutoMode()" aria-label="Toggle Auto Apply">
            <div class="toggle-knob"></div>
          </button>
          <span id="auto-mode-label" class="toggle-label">{'Active' if auto_mode else 'Off'}</span>
        </div>
        <p class="settings-hint">When active, verified matching roles are prepared and submitted automatically. Toggling saves immediately.</p>
      </div>

      <div class="settings-field" style="margin-top:24px;">
        <label for="daily-limit-input">Daily application limit</label>
        <div style="max-width:180px;">
          <input id="daily-limit-input" class="settings-input" type="number" min="1" max="100" value="{daily_limit}">
        </div>
        <p class="settings-hint">Maximum applications Applivo can process in a 24-hour period (1–100).</p>
      </div>

      <div class="settings-field" style="margin-top:24px;">
        <label for="min-score-input">AI Match Score Threshold</label>
        <div class="settings-slider-row">
          <input id="min-score-input" class="settings-range" type="range" min="1" max="10" value="{min_score}"
                 oninput="document.getElementById('min-score-val').textContent = this.value + '/10'">
          <span id="min-score-val" class="score-badge score-high">{min_score}/10</span>
        </div>
        <p class="settings-hint">Minimum AI match score required before queuing a job for automated application.</p>
      </div>

      <div class="settings-actions-bar">
        <span class="settings-hint" style="margin-top:0;">Changes persist to both your local database and profile config.</span>
        <button type="button" id="save-settings-btn" class="btn-primary btn-sm" onclick="saveSettings()">Save Settings</button>
      </div>
    </div>

    <div class="settings-group">
      <h3>Target Companies &amp; Materials</h3>

      <div class="settings-field">
        <label>Target Companies</label>
        <div id="target-companies-chips" class="settings-chips" data-companies="{companies_json}"></div>
        <div class="settings-add-row">
          <input id="new-company-input" class="settings-input" type="text" placeholder="Add company slug (e.g. stripe)" list="known-companies-list">
          <datalist id="known-companies-list">
            <option value="stripe"><option value="cloudflare"><option value="affirm"><option value="pinterest">
            <option value="datadog"><option value="roblox"><option value="samsara"><option value="duolingo">
            <option value="twitch"><option value="palantir"><option value="ramp"><option value="replit"><option value="gitlab">
          </datalist>
          <button type="button" class="btn-secondary btn-sm" onclick="addCompanyChip()">Add</button>
        </div>
        <p class="settings-hint">Add or remove company boards, then click <strong>Save Settings</strong> above to persist.</p>
      </div>

      <div class="settings-field" style="margin-top:24px;">
        <label>Resume</label>
        <div class="resume-card">
          <div class="resume-icon">{doc_svg}</div>
          <div class="resume-details">
            <div class="resume-name">{html.escape(resume_name)}</div>
            <div class="resume-status-row">
              <span class="status-badge {badge_class}">{resume_status}</span>
              <span class="resume-meta">Attached to autopilot pipeline</span>
            </div>
          </div>
          <div style="margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;">
            {'<a href="/api/resume" target="_blank" class="btn-secondary btn-sm">View PDF ↗</a>' if resume_exists else ''}
            <a href="/onboarding" class="btn-secondary btn-sm">Update in Onboarding →</a>
          </div>
        </div>
      </div>
    </div>

    <div class="settings-group">
      <h3>Telegram Notifications</h3>
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
        <div>
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">
            <span class="status-badge {'applied' if tg_configured else 'queued'}">{'Connected' if tg_configured else 'Not Configured'}</span>
            <span class="text-muted text-sm">Chat ID: {html.escape(tg_masked)}</span>
          </div>
          <p class="settings-hint" style="margin-top:4px;">Receive instant alerts when an application pauses for custom questions or manual review.</p>
        </div>
        <button type="button" class="btn-secondary btn-sm" onclick="sendTestTelegram()">Send Test Alert</button>
      </div>
    </div>

    <div class="settings-group settings-danger-zone">
      <h3>Danger Zone</h3>
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
        <div>
          <strong style="font-size:0.9rem;color:var(--text);">Clear Failure Logs</strong>
          <p class="settings-hint" style="margin-top:2px;">Truncates historical entries in <code>logs/failures.log</code> without affecting applications in the database.</p>
        </div>
        <button type="button" class="btn-action-skip" onclick="clearFailureLogs()">Clear Logs</button>
      </div>
    </div>

    <div id="settings-toast" class="settings-toast" role="status" aria-live="polite"></div>

    <script>
      let _autoModeState = {'true' if auto_mode else 'false'};
      let _targetCompanies = [];
      (function initSettingsState() {{
        const el = document.getElementById('target-companies-chips');
        if (el) {{
          try {{ _targetCompanies = JSON.parse(el.getAttribute('data-companies') || '[]'); }} catch (e) {{ _targetCompanies = []; }}
          renderCompanyChips();
        }}
      }})();

      function showSettingsToast(msg, isError) {{
        const toast = document.getElementById('settings-toast');
        if (!toast) return;
        toast.textContent = msg;
        toast.className = 'settings-toast show' + (isError ? ' error' : '');
        clearTimeout(window._toastTimer);
        window._toastTimer = setTimeout(() => {{ toast.classList.remove('show'); }}, 3200);
      }}

      function renderCompanyChips() {{
        const container = document.getElementById('target-companies-chips');
        if (!container) return;
        if (!_targetCompanies.length) {{
          container.innerHTML = '<span class="text-muted text-sm">No target companies configured</span>';
          return;
        }}
        container.innerHTML = _targetCompanies.map((c, idx) =>
          `<span class="settings-chip-editable">${{c}} <button type="button" class="chip-remove-btn" aria-label="Remove ${{c}}" onclick="removeCompanyChip(${{idx}})">×</button></span>`
        ).join('');
      }}

      function addCompanyChip() {{
        const input = document.getElementById('new-company-input');
        const val = (input?.value || '').trim().toLowerCase();
        if (!val) return;
        if (!_targetCompanies.includes(val)) {{
          _targetCompanies.push(val);
          renderCompanyChips();
        }}
        input.value = '';
      }}

      function removeCompanyChip(idx) {{
        _targetCompanies.splice(idx, 1);
        renderCompanyChips();
      }}

      async function toggleAutoMode() {{
        _autoModeState = !_autoModeState;
        const btn = document.getElementById('auto-mode-toggle');
        const lbl = document.getElementById('auto-mode-label');
        if (btn) {{
          btn.classList.toggle('active', _autoModeState);
          btn.setAttribute('aria-checked', _autoModeState ? 'true' : 'false');
        }}
        if (lbl) lbl.textContent = _autoModeState ? 'Active' : 'Off';
        await saveSettings(true);
      }}

      async function saveSettings(fromToggle) {{
        const limitEl = document.getElementById('daily-limit-input');
        const scoreEl = document.getElementById('min-score-input');
        const daily_apply_limit = parseInt(limitEl?.value || '20', 10);
        const min_match_score = parseInt(scoreEl?.value || '6', 10);
        const btn = document.getElementById('save-settings-btn');
        if (btn && !fromToggle) {{ btn.disabled = true; btn.textContent = 'Saving...'; }}
        try {{
          const res = await fetch('/api/settings', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{
              auto_mode: _autoModeState,
              daily_apply_limit,
              min_match_score,
              target_companies: _targetCompanies
            }})
          }});
          const data = await res.json();
          if (res.ok && data.status === 'ok') {{
            showSettingsToast(fromToggle ? ('Auto Apply ' + (_autoModeState ? 'enabled' : 'disabled') + ' & saved') : 'Settings saved successfully');
          }} else {{
            showSettingsToast(data.detail || 'Failed to save settings', true);
          }}
        }} catch (err) {{
          showSettingsToast('Network error saving settings', true);
        }} finally {{
          if (btn && !fromToggle) {{ btn.disabled = false; btn.textContent = 'Save Settings'; }}
        }}
      }}

      async function sendTestTelegram() {{
        try {{
          const res = await fetch('/api/settings/test-telegram', {{ method: 'POST' }});
          const data = await res.json();
          if (res.ok && data.status === 'ok') showSettingsToast('Test Telegram alert sent');
          else showSettingsToast(data.detail || 'Telegram not configured or failed', true);
        }} catch (err) {{
          showSettingsToast('Network error sending test alert', true);
        }}
      }}

      async function clearFailureLogs() {{
        if (!confirm('Clear all entries in logs/failures.log?')) return;
        try {{
          const res = await fetch('/api/settings/clear-logs', {{ method: 'POST' }});
          const data = await res.json();
          if (res.ok && data.status === 'ok') showSettingsToast('Failure logs cleared');
          else showSettingsToast(data.detail || 'Failed to clear logs', true);
        }} catch (err) {{
          showSettingsToast('Network error clearing logs', true);
        }}
      }}
    </script>
    """
    return _dashboard_page(content, active="settings")


# ============================================================
# FastAPI Integration
# ============================================================
try:
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
    from fastapi.staticfiles import StaticFiles

    app = FastAPI(title="Applivo")

    # Mount static files
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    # --- Landing Page ---
    @app.get("/", response_class=HTMLResponse)
    def landing_page():
        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            return HTMLResponse(content=index_path.read_text(encoding="utf-8"))
        return HTMLResponse(content="<h1>Applivo</h1><p>Static files not found.</p>")

    # --- Candidate Login Routes ---
    @app.get("/login", response_class=HTMLResponse)
    def login_get():
        return HTMLResponse(content=_render_login())

    @app.post("/api/login")
    async def login_post(request: Request):
        try:
            data = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        email = (data.get("email") or "").strip()
        phone = (data.get("phone") or "").strip()
        github = (data.get("github") or "").strip()

        if not email or not phone or not github:
            raise HTTPException(status_code=400, detail="Email, phone, and GitHub are required.")
        if "@" not in email:
            raise HTTPException(status_code=400, detail="A valid email address is required.")

        # Wipe old/default profile details; anchor strictly to candidate login credentials
        clean_profile = {
            "first_name": "",
            "last_name": "",
            "email": email,
            "phone": phone,
            "github_url": github,
            "linkedin_url": "",
            "portfolio_url": "",
            "location": "",
            "college": "",
            "college_location": "",
            "education": "",
            "graduation_year": "",
            "has_experience": True,
            "experience_years": None,
            "experience_role": "",
            "experience_details": "",
            "projects": "",
            "project_list": [],
            "skills": [],
            "technologies": [],
            "preferred_roles": ["Software Engineer"],
            "field_preferences": ["Software Engineer"],
            "preferred_locations": ["Remote"],
            "location_preferences": ["Remote"],
            "work_modes": ["remote", "hybrid", "onsite"],
            "work_preference": "remote, hybrid, onsite",
            "employment_type": "full-time",
            "target_companies": ["gitlab"],
            "daily_apply_limit": 20,
            "auto_mode": True,
            "resume_text": "",
            "resume_path": "",
        }
        save_profile_to_db(clean_profile)
        try:
            with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                json.dump(clean_profile, f, indent=2)
        except Exception:
            pass

        return JSONResponse(content={"status": "ok", "redirect": "/onboarding/choice"})

    # --- Setup Choice Route ---
    @app.get("/onboarding/choice", response_class=HTMLResponse)
    def onboarding_choice_get():
        return HTMLResponse(content=_render_onboarding_choice())

    # --- Onboarding Form Route ---
    @app.get("/onboarding", response_class=HTMLResponse)
    def onboarding_get(request: Request):
        mode = request.query_params.get("mode", "")
        return HTMLResponse(content=_render_onboarding(mode=mode))

    @app.post("/api/upload-resume")
    async def upload_resume_endpoint(request: Request):
        content_type = request.headers.get("content-type", "")
        file_bytes = b""
        filename = "resume.pdf"
        
        if "multipart/form-data" in content_type:
            form = await request.form()
            upload_file = form.get("file")
            if upload_file and hasattr(upload_file, "read"):
                file_bytes = await upload_file.read()
                filename = getattr(upload_file, "filename", "resume.pdf") or "resume.pdf"
        else:
            try:
                body = await request.json()
                if "base64" in body:
                    import base64
                    file_bytes = base64.b64decode(body["base64"])
                    filename = body.get("filename", "resume.pdf")
            except Exception:
                file_bytes = await request.body()

        if not file_bytes:
            raise HTTPException(status_code=400, detail="No resume file content provided.")

        config_dir = Path(__file__).resolve().parent.parent / "config"
        config_dir.mkdir(exist_ok=True)
        safe_name = Path(filename).name or "candidate_resume.pdf"
        if not safe_name.lower().endswith(".pdf"):
            safe_name += ".pdf"
        save_path = config_dir / safe_name
        save_path.write_bytes(file_bytes)

        extracted_text = extract_text_from_pdf(save_path)
        parsed = parse_resume_text(extracted_text)
        rel_path = f"config/{safe_name}"
        parsed["resume_path"] = rel_path
        parsed["resume_text"] = extracted_text[:1200]

        existing = get_profile_from_db() or {}
        merged = dict(existing)
        for k, v in parsed.items():
            if v:
                merged[k] = v
        merged["resume_path"] = rel_path
        merged["resume_text"] = extracted_text[:1200]
        save_profile_to_db(merged)
        try:
            if PROFILE_PATH.exists():
                with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                    json.dump(merged, f, indent=2)
        except Exception:
            pass

        return JSONResponse(content={
            "status": "ok",
            "message": "Resume uploaded and parsed successfully",
            "filename": safe_name,
            "resume_path": rel_path,
            "parsed": parsed
        })

    @app.post("/api/delete-resume")
    async def delete_resume_endpoint():
        existing = get_profile_from_db() or {}
        old_path = existing.get("resume_path")
        if old_path:
            full_path = Path(__file__).resolve().parent.parent / old_path
            if full_path.exists():
                try:
                    full_path.unlink()
                except Exception:
                    pass
        existing["resume_path"] = ""
        existing["resume_text"] = ""
        save_profile_to_db(existing)
        try:
            if PROFILE_PATH.exists():
                with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                    json.dump(existing, f, indent=2)
        except Exception:
            pass
        return JSONResponse(content={"status": "ok", "message": "Resume deleted successfully"})

    @app.post("/api/onboarding")
    async def onboarding_post(request: Request):
        try:
            data = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        first_name = (data.get("first_name") or "").strip()
        last_name = (data.get("last_name") or "").strip()
        email = (data.get("email") or "").strip()

        if not first_name or not last_name or not email:
            raise HTTPException(status_code=400, detail="First name, last name, and email are required.")
        if "@" not in email:
            raise HTTPException(status_code=400, detail="A valid email address is required.")

        existing = get_profile_from_db()
        if not existing:
            try:
                existing = load_profile_json()
            except Exception:
                existing = {}

        project_list = data.get("project_list", existing.get("project_list", []))
        projects_str = (data.get("projects") or "").strip()
        if not projects_str and project_list:
            projects_str = "\n\n".join(
                f"{p.get('name', 'Project')}{' (' + p.get('link') + ')' if p.get('link') else ''}: {p.get('desc', '')}"
                for p in project_list if p.get('name') or p.get('desc')
            )

        updated = dict(existing)
        updated.update({
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": (data.get("phone") or "").strip(),
            "location": (data.get("location") or "").strip(),
            "country": (data.get("country") or "").strip(),
            "linkedin_url": (data.get("linkedin_url") or "").strip(),
            "github_url": (data.get("github_url") or "").strip(),
            "portfolio_url": (data.get("portfolio_url") or "").strip(),
            "college": (data.get("college") or "").strip(),
            "college_location": (data.get("college_location") or "").strip(),
            "education": (data.get("education") or "").strip(),
            "graduation_year": (data.get("graduation_year") or "").strip(),
            "has_experience": bool(data.get("has_experience", True)),
            "experience_years": data.get("experience_years"),
            "experience_details": (data.get("experience_details") or "").strip(),
            "projects": projects_str,
            "project_list": project_list,
            "skills": data.get("skills", existing.get("skills", [])),
            "technologies": data.get("technologies", existing.get("technologies", [])),
            "preferred_roles": data.get("preferred_roles", existing.get("preferred_roles", [])),
            "field_preferences": data.get("preferred_roles", existing.get("field_preferences", [])),
            "preferred_locations": data.get("preferred_locations", existing.get("preferred_locations", [])),
            "location_preferences": data.get("preferred_locations", existing.get("location_preferences", [])),
            "work_modes": data.get("work_modes", existing.get("work_modes", ["remote"])),
            "work_preference": (", ".join(data.get("work_modes", [])) if isinstance(data.get("work_modes"), list) else (data.get("work_preference") or "remote")),
            "employment_type": data.get("employment_type", existing.get("employment_type", "full-time")),
            "resume_path": data.get("resume_path", existing.get("resume_path", "")),
        })
        save_profile_to_db(updated)

        try:
            if PROFILE_PATH.exists():
                with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                    json.dump(updated, f, indent=2)
        except Exception:
            pass

        return JSONResponse(content={"status": "ok", "redirect": "/dashboard"})

    # --- Dashboard Pages ---
    @app.get("/dashboard", response_class=HTMLResponse)
    def dashboard_overview():
        return HTMLResponse(content=_render_overview())

    @app.get("/dashboard/jobs", response_class=HTMLResponse)
    def dashboard_jobs(page: int = 1, bucket: str = "all"):
        return HTMLResponse(content=_render_jobs(page=max(1, page), bucket_filter=bucket))

    @app.get("/dashboard/manual", response_class=HTMLResponse)
    def dashboard_manual():
        return HTMLResponse(content=_render_manual())

    @app.get("/dashboard/applications", response_class=HTMLResponse)
    def dashboard_applications(page: int = 1, status: str = "ALL", bucket: str = "all"):
        return HTMLResponse(content=_render_applications(page=max(1, page), status_filter=status, bucket_filter=bucket))

    @app.get("/dashboard/profile", response_class=HTMLResponse)
    def dashboard_profile():
        return HTMLResponse(content=_render_profile())

    @app.get("/dashboard/settings", response_class=HTMLResponse)
    def dashboard_settings():
        return HTMLResponse(content=_render_settings())

    # --- API Endpoints ---
    @app.get("/screenshots/{filename}")
    def get_screenshot(filename: str):
        file_path = SCREENSHOTS_DIR / filename
        if file_path.exists():
            return FileResponse(file_path)
        raise HTTPException(status_code=404, detail="Screenshot not found")

    @app.get("/api/stats")
    def get_stats():
        return _get_stats()

    @app.get("/api/jobs")
    def api_jobs():
        init_db()
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT j.id, j.company, j.title, j.source, j.url, j.location,
                       j.employment_type, COALESCE(j.apply_method, 'manual') AS apply_method,
                       j.posted_at, a.score, a.status
                FROM jobs j LEFT JOIN applications a ON a.job_id = j.id
                ORDER BY a.score DESC LIMIT 100
            """).fetchall()
            return [dict(r) for r in rows]

    @app.get("/api/applications")
    def api_applications():
        init_db()
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT a.id, a.status, a.score, a.pending_reason, a.cover_letter,
                       a.screenshot_path, a.retry_count, a.last_error,
                       j.company, j.title, j.source, j.url
                FROM applications a JOIN jobs j ON a.job_id = j.id
                ORDER BY a.updated_at DESC LIMIT 100
            """).fetchall()
            return [dict(r) for r in rows]

    @app.get("/api/profile")
    def api_profile():
        profile = get_profile_from_db()
        if not profile:
            try:
                profile = load_profile_json()
            except FileNotFoundError:
                profile = {}
        return profile

    @app.get("/api/resume")
    def api_resume():
        profile = get_profile_from_db()
        if not profile:
            try:
                profile = load_profile_json()
            except FileNotFoundError:
                profile = {}
        raw_resume = (profile.get("resume_path") or "").strip()
        if raw_resume and Path(raw_resume).exists():
            return FileResponse(raw_resume, media_type="application/pdf", filename=Path(raw_resume).name)
        raise HTTPException(status_code=404, detail="Resume PDF not found")

    @app.post("/api/settings")
    async def save_settings_api(request: Request):
        try:
            data = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        init_db()
        existing = get_profile_from_db()
        if not existing:
            try:
                existing = load_profile_json()
            except Exception:
                existing = {}

        try:
            daily_limit = int(data.get("daily_apply_limit", existing.get("daily_apply_limit", 20)))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Daily limit must be an integer")
        if daily_limit < 1 or daily_limit > 100:
            raise HTTPException(status_code=400, detail="Daily limit must be between 1 and 100")

        try:
            min_score = int(data.get("min_match_score", existing.get("min_match_score", 6)))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Minimum match score must be an integer")
        min_score = max(1, min(10, min_score))

        auto_mode = bool(data.get("auto_mode", existing.get("auto_mode", False)))
        raw_companies = data.get("target_companies", existing.get("target_companies", []))
        if not isinstance(raw_companies, list):
            raise HTTPException(status_code=400, detail="target_companies must be a list")
        target_companies = [str(c).strip().lower() for c in raw_companies if str(c).strip()]

        updated = dict(existing)
        updated.update({
            "auto_mode": auto_mode,
            "daily_apply_limit": daily_limit,
            "min_match_score": min_score,
            "target_companies": target_companies,
        })
        save_profile_to_db(updated)

        try:
            if PROFILE_PATH.exists():
                with open(PROFILE_PATH, "w", encoding="utf-8") as f:
                    json.dump(updated, f, indent=2)
        except Exception:
            pass

        return JSONResponse(content={
            "status": "ok",
            "auto_mode": auto_mode,
            "daily_apply_limit": daily_limit,
            "min_match_score": min_score,
            "target_companies": target_companies,
        })

    @app.post("/api/settings/test-telegram")
    def test_telegram_api():
        from notifier import send_telegram_message
        ok = send_telegram_message("Applivo Settings Test: Telegram alerts are connected.")
        if not ok:
            raise HTTPException(status_code=400, detail="Telegram delivery failed or credentials missing.")
        return JSONResponse(content={"status": "ok"})

    @app.post("/api/settings/clear-logs")
    def clear_logs_api():
        log_path = Path(__file__).resolve().parent.parent / "logs" / "failures.log"
        if log_path.exists():
            log_path.write_text("", encoding="utf-8")
        return JSONResponse(content={"status": "ok"})

    @app.post("/api/resolve/{app_id}")
    def resolve_application(app_id: str, status: str = "APPLIED"):
        init_db()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                UPDATE applications
                SET status = ?, pending_reason = NULL, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (status, app_id))
        return JSONResponse(content={"status": "ok", "app_id": app_id, "new_status": status})

    @app.post("/api/manual-outcome/{app_id}")
    def manual_outcome(app_id: str, outcome: str = "APPLIED"):
        outcome_upper = outcome.strip().upper()
        init_db()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                UPDATE applications
                SET manual_outcome = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (outcome_upper, outcome_upper, app_id))
        return JSONResponse(content={"status": "ok", "app_id": app_id, "outcome": outcome_upper})

except ImportError:
    app = None


# Self-test
if __name__ == "__main__":
    init_db()
    html = _render_overview()
    assert "Applivo Dashboard" in html, "Dashboard render failed!"
    print("Dashboard test passed.")
