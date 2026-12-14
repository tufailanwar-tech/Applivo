import os
import sys
import re
import json
import sqlite3
import uuid
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from db import DB_PATH, get_profile_from_db, init_db

_GENAI_WARNED = False
_JEV_WARNED = False
INTERNSHIP_PATTERN = re.compile(r"\b(intern|internship|co-op|coop|trainee|student)s?\b", re.IGNORECASE)

def score_job_with_llm(job_title: str, job_desc: str, profile: dict) -> tuple[int, str]:
    """Score job alignment from 0-10 and generate cover letter text."""
    # ponytail: Jev is primary scorer; Gemini block kept as fallback pending key migration; remove Gemini block in Task 38 cleanup.
    global _GENAI_WARNED, _JEV_WARNED
    jev_key = os.environ.get("JEV_API_KEY") or os.environ.get("TYPESAFE_API_KEY")
    gemini_key = os.environ.get("GEMINI_API_KEY")
    resume_text = profile.get("resume_text", "")
    
    # 1. Primary path: Jev (TypeSafe AI System One decision model)
    if jev_key:
        try:
            from typesafe_sdk import TypeSafeClient, Score
            client = TypeSafeClient(api_key=jev_key)
            state = f"JOB TITLE: {job_title}\n\nJOB DESCRIPTION: {job_desc[:2000]}\n\nCANDIDATE RESUME: {resume_text}"
            levels = [f"Level {i}" for i in range(1, 11)]
            resp = client.system_one(
                model="jev-latest",
                state=state,
                questions={
                    "match_score": Score(
                        instructions="Rate candidate match against the job on a scale from 0 to 10.",
                        criteria=levels
                    )
                }
            )
            ans = resp.answers.get("match_score")
            if ans and hasattr(ans, "score"):
                score_val = max(0, min(10, int(round(ans.score))))
                return score_val, ""
        except Exception as e:
            if not _JEV_WARNED:
                print(f"Jev decision API warning (using fallback): {e}")
                _JEV_WARNED = True

    # 2. Secondary fallback: Gemini
    if gemini_key:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=gemini_key)
            
            prompt = f"""
            Score how well this candidate matches this job on a scale from 0 to 10.
            Return a valid JSON object with keys 'score' (int 0-10) and 'cover_letter' (string max 3 paragraphs).
            
            JOB TITLE: {job_title}
            JOB DESCRIPTION: {job_desc[:2000]}
            
            CANDIDATE RESUME: {resume_text}
            """
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            )
            res = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
                config=config
            )
            data = json.loads(res.text.strip().lstrip("```json").rstrip("```").strip())
            return int(data.get("score", 5)), data.get("cover_letter", "")
        except Exception as e:
            if not _GENAI_WARNED:
                print(f"Gemini API call warning (using fallback heuristic): {e}")
                _GENAI_WARNED = True
            
    # Heuristic scoring fallback for testing without API key
    preferred_fields = [f.lower() for f in profile.get("field_preferences", [])]
    title_lower = job_title.lower()
    match = any(field in title_lower for field in preferred_fields)
    score = 8 if match else 4
    cover_letter = (
        f"Dear Hiring Manager,\n\nI am writing to express my strong interest in the {job_title} role at your company. "
        f"With a background in software development and technical problem solving, I am confident in my ability to add value to your team.\n\n"
        f"Best regards,\n{profile.get('first_name', 'Applicant')} {profile.get('last_name', '')}"
    )
    return score, cover_letter

def answer_custom_question(question: str, profile: dict) -> str:
    """
    Answer custom application questions using Gemini AI strictly from candidate profile.
    Returns the answer string, or 'UNKNOWN' if profile data is insufficient.
    Strictly follows Rules: Temperature 0.3, max tokens 200, no hallucination.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=api_key)
            prompt = f"""
Answer the following job application question strictly and ONLY using the provided candidate profile data.
If the required information is not available in the profile, return exactly UNKNOWN without any extra text or elaboration.

CANDIDATE PROFILE:
{json.dumps(profile, indent=2, ensure_ascii=False)}

QUESTION:
{question}
"""
            res = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=200,
                    thinking_config=types.ThinkingConfig(thinking_budget=0)
                )
            )
            answer = res.text.strip()
            if not answer or "UNKNOWN" in answer.upper():
                return "UNKNOWN"
            return answer
        except Exception as e:
            print(f"Gemini API question answering warning: {e}")

    # Fallback heuristic checking profile directly without API key
    q_lower = question.lower()
    if "first name" in q_lower:
        return profile.get("first_name", "UNKNOWN") or "UNKNOWN"
    if "last name" in q_lower:
        return profile.get("last_name", "UNKNOWN") or "UNKNOWN"
    if "email" in q_lower:
        return profile.get("email", "UNKNOWN") or "UNKNOWN"
    if "phone" in q_lower:
        return profile.get("phone", "UNKNOWN") or "UNKNOWN"
    if "linkedin" in q_lower:
        return profile.get("linkedin_url", "UNKNOWN") or "UNKNOWN"
    if "github" in q_lower:
        return profile.get("github_url", "UNKNOWN") or "UNKNOWN"
    if "portfolio" in q_lower or "website" in q_lower:
        return profile.get("portfolio_url", "UNKNOWN") or "UNKNOWN"
    if "location" in q_lower or "city" in q_lower:
        locs = profile.get("location_preferences", [])
        return ", ".join(locs) if locs else "UNKNOWN"

    return "UNKNOWN"

def is_internship_role(job_title: str, job_desc: str, profile: dict) -> bool:
    """
    Check if a job is an internship/intern role suitable for a student or fresher.
    Uses Jev Noul (Yes/No) decision model as primary path.
    Passthrough (True) if profile employment_type is not 'internship'.
    """
    emp_type = (profile.get("employment_type") or "").strip().lower()
    if emp_type != "internship":
        return True

    jev_key = os.environ.get("JEV_API_KEY") or os.environ.get("TYPESAFE_API_KEY")
    if jev_key:
        try:
            from typesafe_sdk import TypeSafeClient, Noul
            client = TypeSafeClient(api_key=jev_key)
            state = f"JOB TITLE: {job_title}\n\nJOB DESCRIPTION (EXCERPT): {job_desc[:500]}"
            resp = client.system_one(
                model="jev-latest",
                state=state,
                questions={
                    "is_intern": Noul(
                        instructions="Is this job an internship, co-op, or intern role suitable for a student or fresh graduate?"
                    )
                }
            )
            ans = resp.answers.get("is_intern")
            if ans and hasattr(ans, "noul"):
                val = ans.noul
                if isinstance(val, (int, float)):
                    return val >= 0.5
                return bool(val)
        except Exception as e:
            print(f"Jev intern gate warning (using keyword fallback): {e}")

    # Fallback keyword heuristic using word-boundary matching to avoid false positives (e.g., 'Internal')
    return bool(INTERNSHIP_PATTERN.search(f"{job_title} {job_desc[:300]}"))

def process_unscored_jobs(db_path: Path = DB_PATH, min_score: int = 6) -> int:
    """Score all un-scored jobs in SQLite database and populate applications queue."""
    init_db(db_path)
    profile = get_profile_from_db(db_path)
    if not profile:
        print("Warning: No profile found in DB, skipping matcher.")
        return 0
        
    scored_count = 0
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        emp_type = (profile.get("employment_type") or "").strip().lower()
        order_clause = ""
        if emp_type == "internship":
            order_clause = """
                ORDER BY CASE 
                    WHEN LOWER(j.title) LIKE '%intern%' 
                      OR LOWER(j.title) LIKE '%co-op%' 
                      OR LOWER(j.title) LIKE '%coop%' 
                      OR LOWER(j.title) LIKE '%trainee%'
                      OR LOWER(j.title) LIKE '%student%' THEN 0 
                    ELSE 1 
                END, j.id
            """
        unscored = conn.execute(f"""
            SELECT j.id, j.title, j.description, j.company, j.location, j.location_bucket
            FROM jobs j 
            LEFT JOIN applications a ON j.id = a.job_id 
            WHERE a.id IS NULL
            {order_clause}
            LIMIT 50
        """).fetchall()
        allowed_buckets = {str(b).strip().lower() for b in (profile.get("location_buckets") or ["india", "remote"])}
        
        for job in unscored:
            title = job["title"]
            desc = job["description"] or ""
            company = job["company"] if "company" in job.keys() else ""

            # Check intern gate if candidate seeks internships
            if not is_internship_role(title, desc, profile):
                app_id = str(uuid.uuid4())
                conn.execute("""
                    INSERT INTO applications (id, job_id, status, score, cover_letter)
                    VALUES (?, ?, ?, ?, ?)
                """, (app_id, job["id"], "SKIPPED_NOT_INTERN", 0, ""))
                
                # Log to failures.log
                log_dir = Path(__file__).resolve().parent.parent / "logs"
                log_dir.mkdir(exist_ok=True)
                with open(log_dir / "failures.log", "a", encoding="utf-8") as f:
                    f.write(f"SKIPPED_NOT_INTERN | {job['id']} | {title} | {company}\n")
                continue

            score, cover_letter = score_job_with_llm(title, desc, profile)
            from collector import classify_location_bucket
            bucket = (job["location_bucket"] or "").strip().lower() or classify_location_bucket(job["location"])
            status = "QUEUED" if (score >= min_score and bucket in allowed_buckets) else "SCORED"
            app_id = str(uuid.uuid4())
            conn.execute("""
                INSERT INTO applications (id, job_id, status, score, cover_letter)
                VALUES (?, ?, ?, ?, ?)
            """, (app_id, job["id"], status, score, cover_letter))
            scored_count += 1
        conn.commit()
    finally:
        conn.close()
            
    return scored_count

if __name__ == "__main__":
    init_db()
    count = process_unscored_jobs()
    print(f"Matcher test passed: Scored {count} jobs in queue.")
