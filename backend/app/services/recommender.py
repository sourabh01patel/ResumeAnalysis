import json
from typing import Any, Dict, List
import httpx
from app.config import get_settings

settings = get_settings()


def _rule_based_recommendations(
    parsed_resume: Dict[str, Any],
    match_result: Dict[str, Any],
    job_title: str,
) -> List[Dict[str, str]]:
    """
    Generate honest, actionable recommendations grounded strictly in the parsed resume
    and job description gap. Never invents qualifications or experience.
    """
    recs: List[Dict[str, str]] = []
    missing_skills: List[str] = match_result.get("missing_skills", [])
    sections = set(parsed_resume.get("sections_detected", []))
    breakdown = match_result.get("score_breakdown", {})
    missing_keywords: List[str] = breakdown.get("missing_keywords", [])

    if missing_skills:
        top_missing = ", ".join(missing_skills[:6])
        recs.append({
            "category": "Skills Gap",
            "priority": "High",
            "title": "Address Missing Job-Required Skills",
            "suggestion": (
                f"The '{job_title}' description highlights {top_missing}. "
                "If you already have hands-on experience with any of these, add them explicitly to your "
                "Skills and Experience sections. If not, consider building a small project or upskilling "
                "before applying—never list skills you cannot demonstrate."
            ),
        })

    if missing_keywords:
        recs.append({
            "category": "Keywords",
            "priority": "Medium",
            "title": "Align Terminology with the Job Description",
            "suggestion": (
                f"Key domain terms missing from your resume include: {', '.join(missing_keywords[:6])}. "
                "Where accurate to your actual work, mirror the exact phrasing used in the job posting."
            ),
        })

    if "summary" not in sections:
        recs.append({
            "category": "Professional Summary",
            "priority": "Medium",
            "title": "Add a Targeted Professional Summary",
            "suggestion": (
                f"Include a concise 2–3 line summary at the top tailored to '{job_title}', "
                "highlighting your verified core stack, years of experience, and primary domain focus."
            ),
        })
    else:
        recs.append({
            "category": "Professional Summary",
            "priority": "Low",
            "title": "Tailor Your Opening Summary",
            "suggestion": (
                f"Refine your existing summary to lead with the skills and accomplishments most relevant "
                f"to '{job_title}'."
            ),
        })

    if "projects" not in sections:
        recs.append({
            "category": "Projects",
            "priority": "Medium",
            "title": "Highlight Relevant Projects",
            "suggestion": (
                "Add a dedicated Projects section detailing real projects you have built, including "
                "the problem solved, architecture/tools used, and measurable outcomes."
            ),
        })
    else:
        recs.append({
            "category": "Projects",
            "priority": "Medium",
            "title": "Strengthen Project Impact Descriptions",
            "suggestion": (
                "Format project bullets using Action + Context + Measurable Result (e.g., latency "
                "reduced, test coverage increased, or users served) based strictly on your actual results."
            ),
        })

    if match_result.get("experience_score", 0) < 70:
        recs.append({
            "category": "Section Structure",
            "priority": "High",
            "title": "Improve Resume Section Completeness",
            "suggestion": (
                "Ensure clear headings for Experience, Education, Skills, and Projects so automated "
                "parsers and recruiters can locate your background quickly."
            ),
        })

    return recs


async def generate_recommendations(
    resume_text: str,
    parsed_resume: Dict[str, Any],
    match_result: Dict[str, Any],
    job_title: str,
    jd_text: str,
) -> List[Dict[str, str]]:
    """
    Generate recommendations using rule-based analysis, optionally enriched by an
    OpenAI-compatible LLM API if LLM_API_KEY is configured.
    """
    base_recs = _rule_based_recommendations(parsed_resume, match_result, job_title)

    if not settings.LLM_API_KEY:
        return base_recs

    prompt = (
        "You are an ethical career coach. Based ONLY on the resume and job description below, "
        "return a JSON array of 3-5 concise improvement recommendations. Each item must have keys: "
        "category, priority (High|Medium|Low), title, suggestion. "
        "CRITICAL RULE: Never invent qualifications, skills, projects, or experience the candidate does not have.\n\n"
        f"Job Title: {job_title}\n"
        f"Missing Skills: {', '.join(match_result.get('missing_skills', [])[:10])}\n"
        f"Resume Excerpt:\n{resume_text[:2500]}\n\n"
        f"Job Description Excerpt:\n{jd_text[:2000]}"
    )

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            if isinstance(parsed, list) and all(isinstance(i, dict) and "suggestion" in i for i in parsed):
                return parsed[:6]
    except Exception:
        pass

    return base_recs
