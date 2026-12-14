import os
import re
import sys
import json
import sqlite3
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from db import DB_PATH, init_db, get_profile_from_db, load_profile_json

DEFAULT_COMPANIES = [
    "stripe", "pinterest", "datadog", "roblox", "samsara",
    "duolingo", "cloudflare", "affirm", "twitch", "mongodb",
    "palantir", "ramp", "replit"
]

AUTO_SUPPORTED_SOURCES = {"greenhouse", "lever"}

def classify_apply_method(source: str, url: str = "") -> str:
    """Classify application path as 'auto' or 'manual' based on ATS platform capability."""
    if source.lower() in AUTO_SUPPORTED_SOURCES:
        return "auto"
    return "manual"


_INDIA_LOC_RE = re.compile(
    r"\b(?:india|bengaluru|bangalore|hyderabad|pune|mumbai|delhi|ncr|gurgaon|gurugram|noida|chennai|kolkata|ahmedabad|vadodara|jaipur|kochi|chandigarh|indore|thiruvananthapuram)\b",
    re.IGNORECASE,
)
_BARE_REMOTE_RE = re.compile(
    r"^(?:remote(?:\s*[-–/:(]\s*(?:anywhere|global|worldwide|wfh)\)?)?|anywhere|worldwide|global|work from home|wfh)$",
    re.IGNORECASE,
)


def classify_location_bucket(location: str | None) -> str:
    """Classify job location into 'india', 'remote', or 'outside_india'."""
    loc = (location or "").strip()
    if not loc:
        return "outside_india"
    if _INDIA_LOC_RE.search(loc):
        return "india"
    cleaned = re.sub(r"\s+", " ", loc).strip(" .,-;")
    if _BARE_REMOTE_RE.fullmatch(cleaned):
        return "remote"
    return "outside_india"

# Known mappings of company slug to its active ATS source(s)
COMPANY_BOARD_MAP = {
    # Greenhouse
    "stripe": ["greenhouse"],
    "pinterest": ["greenhouse"],
    "datadog": ["greenhouse"],
    "roblox": ["greenhouse"],
    "samsara": ["greenhouse"],
    "duolingo": ["greenhouse"],
    "cloudflare": ["greenhouse"],
    "affirm": ["greenhouse"],
    "twitch": ["greenhouse"],
    "mongodb": ["greenhouse"],
    "gitlab": ["greenhouse"],
    # Lever
    "palantir": ["lever"],
    "spotify": ["lever"],
    # Ashby
    "ramp": ["ashby"],
    "replit": ["ashby"],
    "openai": ["ashby"],
}

def fetch_greenhouse_jobs(company: str) -> list[dict]:
    """Fetch public job listings from Greenhouse API for a given company."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                jobs = []
                for j in data.get("jobs", []):
                    jobs.append({
                        "id": f"gh_{j['id']}",
                        "source": "greenhouse",
                        "company": company,
                        "title": j.get("title", ""),
                        "url": j.get("absolute_url", ""),
                        "description": j.get("content", ""),
                        "location": j.get("location", {}).get("name", "Remote")
                    })
                return jobs
    except Exception as e:
        print(f"Warning: Failed fetching Greenhouse jobs for {company}: {e}")
    return []

def fetch_lever_jobs(company: str) -> list[dict]:
    """Fetch public job listings from Lever API for a given company."""
    url = f"https://api.lever.co/v0/postings/{company}?mode=json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                jobs = []
                for j in data:
                    jobs.append({
                        "id": f"lever_{j['id']}",
                        "source": "lever",
                        "company": company,
                        "title": j.get("text", ""),
                        "url": j.get("hostedUrl", ""),
                        "description": j.get("descriptionPlain", ""),
                        "location": j.get("categories", {}).get("location", "Remote")
                    })
                return jobs
    except Exception as e:
        print(f"Warning: Failed fetching Lever jobs for {company}: {e}")
    return []

def fetch_ashby_jobs(company: str) -> list[dict]:
    """Fetch public job listings from Ashby API for a given company."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                jobs = []
                for j in data.get("jobs", []):
                    jobs.append({
                        "id": f"ashby_{j.get('id', '')}",
                        "source": "ashby",
                        "company": company,
                        "title": j.get("title", ""),
                        "url": j.get("jobUrl", f"https://jobs.ashbyhq.com/{company}/{j.get('id', '')}"),
                        "description": j.get("descriptionHtml", j.get("descriptionPlain", "")),
                        "location": j.get("location", "Remote")
                    })
                return jobs
    except Exception as e:
        print(f"Warning: Failed fetching Ashby jobs for {company}: {e}")
    return []

def fetch_remotive_jobs(category: str = "software-dev") -> list[dict]:
    """Fetch remote job postings from Remotive public API."""
    url = f"https://remotive.com/api/remote-jobs?category={category}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                jobs = []
                for j in data.get("jobs", []):
                    jobs.append({
                        "id": f"remotive_{j.get('id', '')}",
                        "source": "remotive",
                        "company": j.get("company_name", "Unknown"),
                        "title": j.get("title", ""),
                        "url": j.get("url", ""),
                        "description": j.get("description", ""),
                        "location": j.get("candidate_required_location", "Remote")
                    })
                return jobs
    except Exception as e:
        print(f"Warning: Failed fetching Remotive jobs: {e}")
    return []

def fetch_external_jobs(query: str = "software engineer", location: str = "remote") -> list[dict]:
    """Optional: Fetch jobs from external job search API if configured via environment variables."""
    api_key = os.environ.get("JOBSEARCH_API_KEY", "").strip()
    endpoint = os.environ.get("JOBSEARCH_API_ENDPOINT", "").strip()
    if not api_key or not endpoint:
        return []
    try:
        url = f"{endpoint}?query={urllib.parse.quote(query)}&location={urllib.parse.quote(location)}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0",
            "Authorization": f"Bearer {api_key}",
            "X-Api-Key": api_key
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                items = data.get("jobs", data if isinstance(data, list) else [])
                jobs = []
                for j in items:
                    jobs.append({
                        "id": f"ext_{j.get('id', '')}",
                        "source": j.get("source", "external"),
                        "company": j.get("company", j.get("company_name", "Unknown")),
                        "title": j.get("title", ""),
                        "url": j.get("url", j.get("link", "")),
                        "description": j.get("description", ""),
                        "location": j.get("location", location),
                        "employment_type": j.get("employment_type", None)
                    })
                return jobs
    except Exception as e:
        print(f"Warning: Failed fetching external jobs: {e}")
    return []

def collect_and_save_jobs(companies: list[str] | None = None, include_remotive: bool = True, db_path: Path = DB_PATH) -> int:
    """Collect jobs from Greenhouse, Lever, Ashby, Remotive, and optional external API, saving new jobs to SQLite."""
    init_db(db_path)
    if not companies:
        try:
            profile = get_profile_from_db(db_path)
            if not profile:
                profile = load_profile_json()
            companies = profile.get("target_companies")
        except Exception:
            companies = None
    if not companies:
        companies = DEFAULT_COMPANIES

    total_saved = 0
    all_jobs = []
    
    # 1. Collect from company boards (Greenhouse, Lever, Ashby)
    for company in companies:
        boards = COMPANY_BOARD_MAP.get(company, [])
        if "greenhouse" in boards:
            all_jobs.extend(fetch_greenhouse_jobs(company))
        if "lever" in boards:
            all_jobs.extend(fetch_lever_jobs(company))
        if "ashby" in boards:
            all_jobs.extend(fetch_ashby_jobs(company))

    # 2. Collect from Remotive category if enabled
    if include_remotive:
        all_jobs.extend(fetch_remotive_jobs("software-dev"))

    # 3. Collect from external job search API if configured
    all_jobs.extend(fetch_external_jobs())

    with sqlite3.connect(db_path) as conn:
        for job in all_jobs:
            if not job.get("url"):
                continue
            apply_method = job.get("apply_method") or classify_apply_method(job.get("source", ""), job.get("url", ""))
            location_bucket = job.get("location_bucket") or classify_location_bucket(job.get("location", ""))
            cursor = conn.execute("""
                INSERT INTO jobs (id, source, company, title, url, description, location, location_bucket, employment_type, apply_method)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO NOTHING
            """, (
                job["id"], job["source"], job["company"], job["title"],
                job["url"], job["description"], job["location"], location_bucket,
                job.get("employment_type"), apply_method
            ))
            if cursor.rowcount > 0:
                total_saved += 1
    return total_saved

if __name__ == "__main__":
    init_db()
    count = collect_and_save_jobs(["gitlab"])
    print(f"Collector test passed: Saved {count} jobs into database.")
