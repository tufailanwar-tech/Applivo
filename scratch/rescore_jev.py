import sys
from pathlib import Path
import sqlite3
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

load_dotenv(ROOT / ".env", override=True)

from db import DB_PATH, init_db, get_profile_from_db
from matcher import score_job_with_llm


def rescore_scored_rows(db_path: Path = DB_PATH, min_score: int = 6) -> None:
    """Re-score existing SCORED rows using Jev Score without touching other statuses."""
    init_db(db_path)
    profile = get_profile_from_db(db_path)
    if not profile:
        raise RuntimeError("No profile found in DB.")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("""
            SELECT a.id AS app_id, a.score AS old_score, j.title, j.description, j.company, j.location
            FROM applications a
            JOIN jobs j ON a.job_id = j.id
            WHERE UPPER(a.status) = 'SCORED'
            ORDER BY CASE WHEN a.score = 4 THEN 0 ELSE 1 END, a.id
        """).fetchall()

        total = len(rows)
        queued_rows = []
        for idx, r in enumerate(rows, 1):
            title = r["title"] or ""
            desc = r["description"] or ""
            new_score, cover_letter = score_job_with_llm(title, desc, profile)
            new_status = "QUEUED" if new_score >= min_score else "SCORED"
            conn.execute("""
                UPDATE applications
                SET status = ?, score = ?, cover_letter = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND UPPER(status) = 'SCORED'
            """, (new_status, new_score, cover_letter, r["app_id"]))

            if new_status == "QUEUED":
                queued_rows.append({
                    "company": r["company"] or "",
                    "title": title,
                    "location": r["location"] or "",
                    "score": new_score,
                })
            if idx % 10 == 0:
                conn.commit()
        conn.commit()

        counts = dict(conn.execute(
            "SELECT UPPER(status), COUNT(*) FROM applications GROUP BY UPPER(status)"
        ).fetchall())

        print(f"RESCORED_TOTAL: {total}")
        print(f"MOVED_TO_QUEUED: {len(queued_rows)}")
        queued_rows.sort(key=lambda x: x["score"], reverse=True)
        print("--- TOP 10 NEWLY QUEUED ---")
        for item in queued_rows[:10]:
            loc_low = (item["location"] + " " + item["title"]).lower()
            flags = []
            if any(k in loc_low for k in ("india", "bengaluru", "bangalore", "hyderabad", "pune", "mumbai", "delhi")):
                flags.append("INDIA")
            if "remote" in loc_low:
                flags.append("REMOTE")
            flag_str = f" [{'/'.join(flags)}]" if flags else ""
            print(f"{item['score']}/10 | {item['company']} | {item['title']} | {item['location']}{flag_str}")

        india_remote = [
            x for x in queued_rows
            if any(k in (x["location"] + " " + x["title"]).lower() for k in ("india", "bengaluru", "bangalore", "hyderabad", "pune", "mumbai", "delhi", "remote"))
        ]
        print(f"INDIA_OR_REMOTE_QUEUED: {len(india_remote)}")
        for item in india_remote:
            print(f"  * {item['score']}/10 | {item['company']} | {item['title']} | {item['location']}")

        pending = counts.get("PENDING", 0)
        queued = counts.get("SCORED", 0) + counts.get("QUEUED", 0)
        applied = counts.get("APPLIED", 0)
        failed = counts.get("FAILED", 0) + counts.get("PERMANENT_FAIL", 0)
        skipped = counts.get("SKIPPED", 0) + counts.get("SKIPPED_NOT_INTERN", 0)
        print(f"RAW_COUNTS: {counts}")
        print(f"DASHBOARD: Pending={pending} | Queued={queued} (SCORED={counts.get('SCORED',0)}, QUEUED={counts.get('QUEUED',0)}) | Applied={applied} | Failed={failed} | Skipped={skipped}")
    finally:
        conn.close()


if __name__ == "__main__":
    rescore_scored_rows()
