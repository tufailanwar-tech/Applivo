import os
import re
import json
from pathlib import Path
from typing import Dict, Any, List

KNOWN_SKILLS = [
    "HTML", "HTML5", "CSS", "CSS3", "JavaScript", "TypeScript", "Python", "Java", "C++", "C#", "C",
    "Go", "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Dart", "SQL", "PostgreSQL", "MySQL", "MongoDB",
    "SQLite", "Redis", "React", "Next.js", "Vue.js", "Angular", "Node.js", "Express", "Django",
    "Flask", "FastAPI", "Spring Boot", "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux",
    "Git", "GitHub", "CI/CD", "GraphQL", "REST APIs", "Microservices", "Playwright", "Selenium",
    "PyTorch", "TensorFlow", "TailwindCSS", "Bootstrap", "Haskell", "Hibernate", "Hadoop"
]

COMMON_COLLEGES = [
    "Harvard University", "Stanford University", "Massachusetts Institute of Technology", "MIT",
    "UC Berkeley", "Carnegie Mellon University", "University of Oxford", "University of Cambridge",
    "IIT Bombay", "IIT Delhi", "IIT Madras", "IIT Kanpur", "IIT Kharagpur", "IIT Roorkee", "BITS Pilani",
    "Delhi University", "Anna University", "National University of Singapore", "University of Washington",
    "Georgia Tech", "UCLA", "University of Toronto", "University of Waterloo", "Purdue University",
    "Parul University"
]

def extract_text_from_pdf(pdf_path: Path | str) -> str:
    """Extract plain text from PDF using pypdf with graceful fallback."""
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        return ""
    try:
        import pypdf
        reader = pypdf.PdfReader(str(pdf_path))
        text_parts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
            if "/Annots" in page:
                for annot in page["/Annots"]:
                    try:
                        obj = annot.get_object()
                        if "/A" in obj and "/URI" in obj["/A"]:
                            text_parts.append(str(obj["/A"]["/URI"]))
                    except Exception:
                        pass
        return "\n".join(text_parts)
    except Exception as e:
        print(f"pypdf extraction warning: {e}")
        try:
            raw = pdf_path.read_bytes()
            # Simple text salvage for ASCII strings
            strings = re.findall(rb"[\x20-\x7E]{4,}", raw)
            return "\n".join(s.decode("latin-1", errors="ignore") for s in strings)
        except Exception:
            return ""

def parse_resume_text(text: str) -> Dict[str, Any]:
    """Parse raw resume text into structured profile candidate fields."""
    result: Dict[str, Any] = {
        "first_name": "",
        "last_name": "",
        "email": "",
        "phone": "",
        "location": "",
        "linkedin_url": "",
        "github_url": "",
        "portfolio_url": "",
        "college": "",
        "college_location": "",
        "education": "",
        "graduation_year": "",
        "has_experience": True,
        "experience_years": 0,
        "experience_details": "",
        "projects": "",
        "skills": [],
        "technologies": [],
        "preferred_roles": ["Software Engineer"],
        "preferred_locations": ["Remote"],
        "work_modes": ["remote", "hybrid", "onsite"],
        "work_preference": "remote",
        "employment_type": "full-time",
        "resume_text": text[:1200].strip() if text else ""
    }

    if not text:
        return result

    # 1. Email extraction
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}", text)
    if email_match:
        result["email"] = email_match.group(0).lower()

    # 2. Phone extraction
    phone_match = re.search(r"(?:\+?\d{1,3}[\s-]?)?\(?\d{3,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}", text)
    if phone_match:
        result["phone"] = phone_match.group(0).strip()

    # 3. LinkedIn & GitHub URLs
    li_match = re.search(r"(?:https?:\/\/)?(?:www\.)?linkedin\.com\/in\/([a-zA-Z0-9_\-]+)", text, re.IGNORECASE)
    if li_match:
        result["linkedin_url"] = f"https://linkedin.com/in/{li_match.group(1)}"

    gh_match = re.search(r"(?:https?:\/\/)?(?:www\.)?github\.com\/([a-zA-Z0-9_\-]+)", text, re.IGNORECASE)
    if gh_match:
        result["github_url"] = f"https://github.com/rec/{gh_match.group(1)}" if "rec" in gh_match.group(1) else f"https://github.com/{gh_match.group(1)}"

    # 4. Name extraction from top lines
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    candidate_name = ""
    for line in lines[:5]:
        if any(bad in line.upper() for bad in ["@", "HTTP", "LINKEDIN", "GITHUB", "CAREER", "OBJECTIVE", "RESUME", "SUMMARY"]):
            continue
        caps_match = re.match(r"^([A-Z\s]{4,30}?)(?=[A-Z][a-z]|\s*\||\s*[-–]|$)", line)
        if caps_match:
            words = caps_match.group(1).split()
            if 2 <= len(words) <= 4:
                candidate_name = caps_match.group(1).strip()
                break
        cleaned = re.sub(r"[^a-zA-Z\s]", "", line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4 and not any(w.lower() in ["career", "objective"] for w in words):
            candidate_name = cleaned
            break

    if candidate_name:
        parts = candidate_name.split()
        result["first_name"] = parts[0].title()
        result["last_name"] = " ".join(parts[1:]).title()

    # 5. College / University extraction
    college_found = ""
    college_loc = ""
    for college in COMMON_COLLEGES:
        if college.lower() in text.lower():
            college_found = college
            break

    if not college_found:
        m_at = re.search(r"(?:student at|at|from)\s+([A-Z][A-Za-z\s]+(?:University|College|Institute))", text, re.IGNORECASE)
        if m_at:
            college_found = m_at.group(1).strip()
        else:
            univ_match = re.search(r"([A-Z][A-Za-z\s]+(?:University|College|Institute of Technology|Institute|Polytechnic))", text)
            if univ_match:
                college_found = univ_match.group(1).strip()

    result["college"] = college_found

    # Location
    loc_match = re.search(r"(?:Location|Address)?[:\s]*([A-Z][a-zA-Z\s]+,\s*[A-Z]{2}|[A-Z][a-zA-Z\s]+,\s*[A-Za-z]+)", text)
    if loc_match:
        result["location"] = loc_match.group(1).strip()
    
    if college_found:
        cloc_match = re.search(re.escape(college_found) + r"[\s,\-\|]+([A-Za-z\s]+,\s*[A-Za-z]{2,})", text)
        if cloc_match:
            result["college_location"] = cloc_match.group(1).strip()
        elif result.get("location"):
            result["college_location"] = result["location"]

    # Degree search
    degree_match = re.search(r"(B\.?S\.?|B\.?Tech|B\.?E\.?|M\.?S\.?|M\.?Tech|MCA|Bachelor|Master)[\w\s\.]*(?:in|of)?[\w\s]{2,30}", text, re.IGNORECASE)
    if degree_match:
        result["education"] = degree_match.group(0).strip()

    # Grad year
    year_match = re.search(r"\b(201\d|202\d|2030)\b", text)
    if year_match:
        result["graduation_year"] = year_match.group(1)

    # 6. Skills extraction
    found_skills: List[str] = []
    text_lower = f" {text.lower()} "
    for sk in KNOWN_SKILLS:
        pattern = r"(?<![a-zA-Z0-9])" + re.escape(sk.lower()) + r"(?![a-zA-Z0-9])"
        if re.search(pattern, text_lower):
            found_skills.append(sk)

    result["skills"] = found_skills[:12]
    result["technologies"] = found_skills[4:14] if len(found_skills) > 4 else found_skills

    # 7. Experience vs Fresher / Projects
    has_exp = True
    fresher_indicators = ["fresher", "seeking entry level", "entry level", "student", "graduating"]
    if any(fi in text_lower for fi in fresher_indicators):
        has_exp = False

    # Look for experience section or duration
    exp_year_match = re.search(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*experience", text, re.IGNORECASE)
    if exp_year_match:
        result["experience_years"] = int(exp_year_match.group(1))
        has_exp = True
    elif not has_exp or "academic projects" in text_lower or "personal projects" in text_lower:
        if "work experience" not in text_lower and "professional experience" not in text_lower:
            has_exp = False
            result["experience_years"] = 0

    result["has_experience"] = has_exp

    # 8. Projects extraction
    proj_idx = text.lower().find("project")
    if proj_idx != -1:
        proj_chunk = text[proj_idx:proj_idx + 400]
        result["projects"] = proj_chunk.strip()

    # 9. LLM Refinement if API Key available
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and len(text) > 100:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=api_key)
            prompt = f"""
You are a resume parsing assistant. Extract candidate profile information from the resume text into the requested JSON schema.
Return valid JSON only.

Resume text:
{text[:3500]}

JSON Schema:
{{
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "phone": "string",
  "location": "string",
  "linkedin_url": "string",
  "github_url": "string",
  "portfolio_url": "string",
  "college": "string",
  "college_location": "string",
  "education": "string",
  "graduation_year": "string",
  "has_experience": boolean,
  "experience_years": number,
  "experience_details": "string",
  "projects": "string",
  "skills": ["string"],
  "technologies": ["string"],
  "preferred_roles": ["string"]
}}
"""
            res = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=800,
                    thinking_config=types.ThinkingConfig(thinking_budget=0)
                )
            )
            parsed = json.loads(res.text)
            for k, v in parsed.items():
                if v:
                    result[k] = v
        except Exception as e:
            print(f"Gemini resume enhancement skipped: {e}")

    if result.get("linkedin_url") and not result["linkedin_url"].startswith("http"):
        result["linkedin_url"] = f"https://{result['linkedin_url']}"
    if result.get("github_url") and not result["github_url"].startswith("http"):
        result["github_url"] = f"https://{result['github_url']}"

    return result
