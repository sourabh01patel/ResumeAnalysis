import json
from typing import Any, Dict, List, Optional
import httpx
from app.config import get_settings
from app.services.nlp_extractor import extract_technical_skills

settings = get_settings()


def _format_job_title(title: str) -> str:
    cleaned = (title or "your target role").strip()
    return cleaned.title() if cleaned.islower() else cleaned


def _rule_based_chat_reply(
    user_message: str,
    resume_text: str,
    parsed_resume: Dict[str, Any],
    analysis_context: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    msg = user_message.lower()
    tech_skills: List[str] = sorted(
        set(parsed_resume.get("technical_skills", [])) | set(extract_technical_skills(resume_text))
    )
    sections: List[str] = parsed_resume.get("sections_detected", [])

    overall = analysis_context.get("overall_score", 0) if analysis_context else None
    missing_skills: List[str] = analysis_context.get("missing_skills", []) if analysis_context else []
    matched_skills: List[str] = analysis_context.get("matched_skills", []) if analysis_context else []
    job_title: str = _format_job_title(
        analysis_context.get("job_title", "your target role") if analysis_context else "your target role"
    )
    breakdown: Dict[str, Any] = analysis_context.get("score_breakdown", {}) if analysis_context else {}
    missing_keywords: List[str] = breakdown.get("missing_keywords", [])

    snippets: List[Dict[str, str]] = []

    if "summary" in msg or "profile" in msg or "headline" in msg:
        combined_verified = list(dict.fromkeys(matched_skills + tech_skills))
        core_stack = ", ".join(combined_verified[:6]) or "your core technologies"
        yrs = parsed_resume.get("estimated_years_experience", 0)
        yrs_phrase = f"{int(yrs)}+ years of experience" if yrs >= 1 else "hands-on experience"
        summary_draft = (
            f"Summary\n"
            f"Results-driven {job_title} with {yrs_phrase} in {core_stack}. "
            f"Focused on building reliable, maintainable solutions. [Add your specific domain achievement]"
        )
        snippets.append({
            "section": "Summary",
            "title": "Tailored Professional Summary Template",
            "content": summary_draft,
        })
        reply = (
            f"A strong Professional Summary at the top of your resume helps recruiters and keyword "
            f"matchers immediately see your fit for **{job_title}**. "
            "I've drafted a template using only your verified skills—click **Insert into Editor**, "
            "customize the bracketed note with a real achievement, and click **Save & Re-Calculate Score**."
        )
        return {"reply": reply, "suggested_snippets": snippets}

    if "skill" in msg or "missing" in msg or "keyword" in msg:
        if missing_skills or missing_keywords:
            missing_str = ", ".join(missing_skills[:8]) if missing_skills else "none"
            kw_str = ", ".join(missing_keywords[:8]) if missing_keywords else "none"
            reply = (
                f"To boost your Skills Match (45% weight) and Keyword Coverage (15% weight) for **{job_title}**:\n"
                f"• **Missing Skills detected:** {missing_str}\n"
                f"• **Missing JD Keywords:** {kw_str}\n\n"
                "Only add skills you genuinely have experience with. If you've used any of these in a project "
                "or previous role, insert the Skills snippet below and mention them in your Experience bullets."
            )
            if missing_skills:
                snippets.append({
                    "section": "Skills",
                    "title": "Skills Section Addition (Keep only what you know)",
                    "content": f"Additional Relevant Skills: {', '.join(missing_skills[:6])}",
                })
        else:
            reply = (
                "Great news—your resume already covers the detected skills for this job description! "
                "Focus on quantifying your impact in your Experience and Projects bullets."
            )
        return {"reply": reply, "suggested_snippets": snippets}

    if "project" in msg or "bullet" in msg or "experience" in msg or "impact" in msg:
        bullet_template = (
            "- Built [Feature/System] using [Tech from your stack], improving [metric, e.g., latency/throughput/accuracy] by [X]%."
        )
        snippets.append({
            "section": "Experience / Projects",
            "title": "Action + Tech + Measurable Impact Bullet",
            "content": bullet_template,
        })
        reply = (
            "Recruiters and ATS parsers reward concrete, quantified bullet points. "
            "Replace passive descriptions (e.g., 'Worked on backend') with **Action Verb + Technology + Measurable Outcome**. "
            "Insert the bullet template into your Experience or Projects section and fill in your real numbers."
        )
        return {"reply": reply, "suggested_snippets": snippets}

    # Default comprehensive score-improvement coaching
    top_actions: List[str] = []
    if overall is not None:
        top_actions.append(f"Your current compatibility score for **{job_title}** is **{overall}%**.")
    if missing_skills:
        top_actions.append(
            f"1. **Close the Skills Gap (45% weight):** Add any of these missing skills you actually know: {', '.join(missing_skills[:6])}."
        )
    if "summary" not in sections:
        top_actions.append("2. **Add a Summary section** at the top tailored to the role.")
    if "projects" not in sections:
        top_actions.append("3. **Add a Projects section** showcasing relevant technical work.")
    if missing_keywords:
        top_actions.append(
            f"4. **Mirror JD terminology:** Naturally weave in accurate terms like {', '.join(missing_keywords[:5])}."
        )
    if len(top_actions) <= 1:
        top_actions.append(
            "1. Quantify your achievements with metrics (%, latency, users, revenue).\n"
            "2. Ensure clear section headers (`Summary`, `Skills`, `Experience`, `Projects`, `Education`)."
        )

    top_actions.append(
        "\nEdit your resume in the **Resume Editor** on the left and click **Save & Re-Calculate Score** to see your updated score immediately!"
    )
    return {"reply": "\n".join(top_actions), "suggested_snippets": snippets}


async def generate_chat_response(
    user_message: str,
    resume_text: str,
    parsed_resume: Dict[str, Any],
    analysis_context: Optional[Dict[str, Any]],
    history: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Generate AI Resume Coach response, using LLM_API_KEY if configured or deterministic NLP coach."""
    if not settings.LLM_API_KEY:
        return _rule_based_chat_reply(user_message, resume_text, parsed_resume, analysis_context)

    context_summary = (
        f"Target Job: {analysis_context.get('job_title', 'N/A')}\n"
        f"Overall Score: {analysis_context.get('overall_score', 'N/A')}%\n"
        f"Matched Skills: {', '.join(analysis_context.get('matched_skills', []))}\n"
        f"Missing Skills: {', '.join(analysis_context.get('missing_skills', []))}\n"
        if analysis_context
        else "No job analysis linked yet.\n"
    )

    system_prompt = (
        "You are ResumeIQ Coach, an ethical AI career assistant helping a candidate improve their resume "
        "and raise their job compatibility score. Return ONLY valid JSON with keys: "
        '`reply` (string, concise actionable advice) and `suggested_snippets` (list of objects with `section`, `title`, `content`). '
        "CRITICAL RULE: Never invent qualifications, skills, projects, or metrics the candidate does not have; use [placeholders] when suggesting templates.\n\n"
        f"{context_summary}\n"
        f"Resume Excerpt:\n{resume_text[:2500]}"
    )

    messages = [{"role": "system", "content": system_prompt}]
    for h in history[-6:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                json={"model": settings.LLM_MODEL, "messages": messages, "temperature": 0.35},
            )
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and "reply" in parsed:
                return {
                    "reply": str(parsed["reply"]),
                    "suggested_snippets": parsed.get("suggested_snippets", [])[:3],
                }
    except Exception:
        pass

    return _rule_based_chat_reply(user_message, resume_text, parsed_resume, analysis_context)
