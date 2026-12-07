import re
from functools import lru_cache
from typing import Any, Dict, List, Optional
from app.utils.skills_db import (
    CONCEPTS_AND_DOMAINS,
    DATABASES,
    FRAMEWORKS_AND_LIBRARIES,
    PROGRAMMING_LANGUAGES,
    SECTION_HEADERS,
    SOFT_SKILLS,
    TECHNICAL_SKILLS,
    TOOLS_AND_PLATFORMS,
)

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(
    r"(?:(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{4})"
)
YEAR_RANGE_REGEX = re.compile(
    r"\b(19\d{2}|20\d{2})\s*[-–—to]+\s*(present|current|now|19\d{2}|20\d{2})\b",
    re.IGNORECASE,
)
EXPLICIT_YEARS_REGEX = re.compile(r"\b(\d{1,2})\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)


@lru_cache(maxsize=1)
def _get_spacy_nlp():
    """Load spaCy English model if installed, otherwise return None."""
    try:
        import spacy

        return spacy.load("en_core_web_sm")
    except Exception:
        return None


def _match_skills(text: str, skill_map: Dict[str, List[str]]) -> List[str]:
    text_lower = text.lower()
    found: List[str] = []
    for canonical, aliases in skill_map.items():
        for alias in aliases:
            escaped = re.escape(alias)
            # Use word-boundary-like check that works for C++, C#, .NET, Node.js
            pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
            if re.search(pattern, text_lower):
                found.append(canonical)
                break
    return sorted(found)


def extract_technical_skills(text: str) -> List[str]:
    return _match_skills(text, TECHNICAL_SKILLS)


def extract_categorized_skills(text: str) -> Dict[str, List[str]]:
    return {
        "programming_languages": _match_skills(text, PROGRAMMING_LANGUAGES),
        "frameworks": _match_skills(text, FRAMEWORKS_AND_LIBRARIES),
        "databases": _match_skills(text, DATABASES),
        "tools": _match_skills(text, TOOLS_AND_PLATFORMS),
        "concepts": _match_skills(text, CONCEPTS_AND_DOMAINS),
    }


def extract_soft_skills(text: str) -> List[str]:
    return _match_skills(text, SOFT_SKILLS)


def _extract_candidate_name(text: str, email: Optional[str]) -> Optional[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    top_text = "\n".join(lines[:6])

    nlp = _get_spacy_nlp()
    if nlp is not None:
        doc = nlp(top_text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                candidate = ent.text.strip()
                if 2 <= len(candidate.split()) <= 4 and not any(ch.isdigit() for ch in candidate):
                    return candidate

    # Heuristic fallback: first clean line without email/phone/URL/header keywords
    blocked = {"resume", "curriculum", "vitae", "cv", "summary", "profile", "experience", "education"}
    for line in lines[:5]:
        lower = line.lower()
        if email and email.lower() in lower:
            continue
        if "http" in lower or "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = [w for w in re.split(r"\s+", line) if w]
        if 2 <= len(words) <= 4 and not any(w.lower() in blocked for w in words):
            if all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
                return line
    return None


def _split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {key: [] for key in SECTION_HEADERS}
    current_section: Optional[str] = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        cleaned_header = re.sub(r"[:\-–—|_]+$", "", line.lower()).strip()
        matched_section = None
        if len(cleaned_header.split()) <= 4:
            for sec_name, aliases in SECTION_HEADERS.items():
                if cleaned_header in aliases:
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            continue

        if current_section:
            sections[current_section].append(line)

    return sections


def _estimate_years_experience(text: str, experience_lines: List[str]) -> float:
    explicit_matches = [int(m.group(1)) for m in EXPLICIT_YEARS_REGEX.finditer(text) if int(m.group(1)) <= 40]
    if explicit_matches:
        return float(max(explicit_matches))

    search_text = "\n".join(experience_lines) if experience_lines else text
    total_years = 0
    current_year = 2026
    for start_str, end_str in YEAR_RANGE_REGEX.findall(search_text):
        start = int(start_str)
        end = current_year if end_str.lower() in {"present", "current", "now"} else int(end_str)
        if 1980 <= start <= end <= current_year + 1:
            total_years += max(1, end - start)

    return float(min(total_years, 40))


def extract_resume_entities(text: str) -> Dict[str, Any]:
    """Extract structured candidate info, skills, and sections from resume text."""
    email_match = EMAIL_REGEX.search(text)
    email = email_match.group(0) if email_match else None

    phone_match = PHONE_REGEX.search(text)
    phone = phone_match.group(0).strip() if phone_match and len(re.sub(r"\D", "", phone_match.group(0))) >= 7 else None

    candidate_name = _extract_candidate_name(text, email)
    categorized = extract_categorized_skills(text)
    technical_skills = sorted(
        set(
            categorized["programming_languages"]
            + categorized["frameworks"]
            + categorized["databases"]
            + categorized["tools"]
            + categorized["concepts"]
        )
    )
    soft_skills = extract_soft_skills(text)
    sections = _split_sections(text)

    sections_detected = [name for name, lines in sections.items() if len(lines) > 0]
    years_exp = _estimate_years_experience(text, sections.get("experience", []))

    return {
        "candidate_name": candidate_name,
        "email": email,
        "phone": phone,
        "technical_skills": technical_skills,
        "programming_languages": categorized["programming_languages"],
        "frameworks": categorized["frameworks"],
        "databases": categorized["databases"],
        "tools": categorized["tools"],
        "concepts": categorized["concepts"],
        "soft_skills": soft_skills,
        "education": sections.get("education", [])[:15],
        "experience": sections.get("experience", [])[:25],
        "projects": sections.get("projects", [])[:20],
        "certifications": sections.get("certifications", [])[:15],
        "estimated_years_experience": years_exp,
        "sections_detected": sections_detected,
    }
