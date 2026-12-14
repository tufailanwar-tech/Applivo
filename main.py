import sys
import time
import argparse
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

# Add src/ to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from db import BASE_DIR, init_db, load_profile_json, save_profile_to_db
from collector import collect_and_save_jobs
from matcher import INTERNSHIP_PATTERN, process_unscored_jobs
from applier import has_valid_phone, process_queued_applications
from notifier import send_telegram_message


def check_live_preflight(profile: dict) -> None:
    errors = []
    if not has_valid_phone(profile.get("phone")):
        message = (
            "Applivo pre-flight warning: the profile phone must contain a valid 10-digit number. "
            "Applications that require a phone will be skipped."
        )
        print(message)
        send_telegram_message(message)

    for key in ("first_name", "last_name"):
        name = profile.get(key)
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{key} is required")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(profile.get("email") or "")):
        errors.append("email must be valid")
    for key in ("github_url", "linkedin_url"):
        try:
            link = urlsplit(str(profile.get(key) or ""))
            if link.scheme == "https" and link.hostname:
                continue
        except ValueError:
            pass
        errors.append(f"{key} must be an HTTPS URL")

    try:
        with (BASE_DIR / str(profile.get("resume_path") or "")).open("rb") as resume:
            resume_ok = resume.read(5) == b"%PDF-"
    except (OSError, ValueError):
        resume_ok = False
    if not resume_ok or not str(profile.get("resume_text") or "").strip():
        errors.append("resume PDF and parsed resume text are required")
    if profile.get("employment_type") != "internship":
        errors.append("employment_type must be internship")
    if type(profile.get("daily_apply_limit")) is not int or profile["daily_apply_limit"] != 5:
        errors.append("daily_apply_limit must be 5")
    for key in ("preferred_roles", "field_preferences"):
        targets = profile.get(key)
        if not isinstance(targets, list) or not any(
            isinstance(target, str) and INTERNSHIP_PATTERN.search(target) for target in targets
        ):
            errors.append(f"{key} must include an internship target")

    for key in ("GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        if not os.environ.get(key, "").strip():
            errors.append(f"{key} is missing")
    if not (os.environ.get("JEV_API_KEY", "").strip() or os.environ.get("TYPESAFE_API_KEY", "").strip()):
        errors.append("JEV_API_KEY or TYPESAFE_API_KEY is required")
    if errors:
        raise ValueError("Live pre-flight failed:\n- " + "\n- ".join(errors))


def run_pipeline(dry_run: bool = True):
    """Run full job application pipeline end-to-end."""
    profile = load_profile_json()
    if not dry_run:
        check_live_preflight(profile)

    print("=== Step 1: Initializing Database & Loading Profile ===")
    init_db()
    save_profile_to_db(profile)
    print("-> Database initialized and profile synced.")

    print("\n=== Step 2: Collecting Jobs (Greenhouse / Lever) ===")
    collected = collect_and_save_jobs(companies=profile.get("target_companies"))
    print(f"-> Collected & saved {collected} new job postings.")

    print("\n=== Step 3: Scoring Jobs with Gemini LLM ===")
    scored = process_unscored_jobs(min_score=6)
    print(f"-> Scored {scored} job postings and updated queue.")

    print("\n=== Step 4: Executing Form Applications (Playwright) ===")
    applied = process_queued_applications(dry_run=dry_run)
    print(f"-> Processed {applied} queued applications (dry_run={dry_run}).")

    print("\n=== Pipeline Execution Complete ===")

def run_loop(interval_hours: int = 6, dry_run: bool = True):
    """Run pipeline continuously every X hours."""
    print(f"Starting pipeline scheduler loop (interval: {interval_hours}h)...")
    while True:
        try:
            run_pipeline(dry_run=dry_run)
        except Exception as e:
            print(f"Pipeline loop error: {e}")
        print(f"\nSleeping for {interval_hours} hours until next run...")
        time.sleep(interval_hours * 3600)

def start_dashboard_server(port: int = 8000):
    """Start local dashboard web server."""
    try:
        import uvicorn
        from dashboard import app
        if app:
            print(f"Launching Auto-Job Applier Dashboard at http://127.0.0.1:{port}")
            uvicorn.run(app, host="127.0.0.1", port=port)
        else:
            print("FastAPI not installed. Run: pip install fastapi uvicorn")
    except ImportError as e:
        print(f"Failed starting dashboard server: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto-Job Applier Pipeline & Service Runner")
    parser.add_argument("--live", action="store_true", help="Execute live form filling instead of dry-run")
    parser.add_argument("--loop", action="store_true", help="Run pipeline continuously in background loop")
    parser.add_argument("--interval", type=int, default=6, help="Interval in hours for --loop mode (default: 6)")
    parser.add_argument("--dashboard", action="store_true", help="Launch interactive web dashboard server")
    parser.add_argument("--port", type=int, default=8000, help="Port for web dashboard (default: 8000)")
    
    args = parser.parse_args()

    if args.dashboard:
        start_dashboard_server(port=args.port)
    elif args.loop:
        run_loop(interval_hours=args.interval, dry_run=not args.live)
    else:
        try:
            run_pipeline(dry_run=not args.live)
        except ValueError as exc:
            sys.exit(str(exc))
