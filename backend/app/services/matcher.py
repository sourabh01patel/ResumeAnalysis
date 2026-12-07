import re
from functools import lru_cache
from typing import Any, Dict, List, Set, Tuple
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.config import get_settings
from app.services.nlp_extractor import (
    extract_categorized_skills,
    extract_soft_skills,
    extract_technical_skills,
)
from app.utils.skills_db import RELATED_SKILLS_MAP, TECHNICAL_SKILLS

settings = get_settings()

EXPERIENCE_REQ_REGEX = re.compile(r"\b(\d{1,2})\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)
# Strict metric regex: percentages, currency, multipliers, or explicit scale units (excludes years/phones)
QUANT_IMPACT_REGEX = re.compile(
    r"(?:\b\d+(?:\.\d+)?%|\$\d[\d,.]*[kKmMbB]?|\b\d+x\b|\b\d+\s*(?:users|clients|customers|requests|rps|qps|ms|seconds|minutes|hours)\b)",
    re.IGNORECASE,
)
NOISE_LINE_REGEX = re.compile(
    r"(https?://|www\.|@[a-zA-Z0-9.-]+|equal opportunity|eeo|salary range|benefits package)",
    re.IGNORECASE,
)

GENERIC_FILLER_WORDS = {
    "ability", "able", "about", "across", "also", "apply", "appropriate", "available",
    "based", "best", "better", "build", "building", "candidate", "candidates", "clean",
    "collaborate", "company", "create", "creating", "current", "day", "deliver",
    "delivering", "demonstrated", "description", "design", "designing", "develop",
    "developing", "development", "different", "diverse", "driven", "duties", "effective",
    "effectively", "ensure", "environment", "equal", "excellent", "existing", "experience",
    "experienced", "familiar", "familiarity", "fast", "focus", "following", "good",
    "great", "grow", "growth", "hands", "have", "having", "help", "helping", "high",
    "highly", "ideal", "impact", "implement", "implementing", "including", "industry",
    "innovative", "join", "key", "know", "knowledge", "large", "lead", "leading",
    "learn", "learning", "level", "like", "looking", "maintain", "maintaining", "make",
    "making", "manage", "managing", "modern", "multiple", "must", "need", "needs",
    "new", "nice", "opportunity", "organization", "other", "overview", "part",
    "participate", "passionate", "people", "perform", "plus", "position", "preferred",
    "prepare", "problem", "problems", "process", "product", "products", "professional",
    "project", "projects", "provide", "providing", "qualifications", "quality", "related",
    "relevant", "reliable", "require", "required", "requirements", "responsibilities",
    "responsibility", "responsible", "results", "role", "roles", "seeking", "senior",
    "service", "services", "several", "should", "similar", "skill", "skills", "software",
    "solution", "solutions", "someone", "stack", "standards", "strong", "structure",
    "support", "supporting", "system", "systems", "take", "team", "teams", "technical",
    "technologies", "technology", "term", "things", "thinking", "time", "title", "today",
    "tool", "tools", "understand", "understanding", "use", "used", "using", "various",
    "want", "way", "well", "will", "work", "working", "write", "writing", "written",
    "year", "years", "yrs", "bacome", "become",
}


@lru_cache(maxsize=1)
def _get_sentence_transformer():
    if not settings.ENABLE_SENTENCE_TRANSFORMERS:
        return None
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(settings.SENTENCE_TRANSFORMER_MODEL)
    except Exception:
        return None


def _split_meaningful_chunks(text: str) -> List[str]:
    """Split text into clean, meaningful chunks, filtering out contact/URL/boilerplate noise."""
    if not text or not text.strip():
        return []

    raw_lines = [line.strip() for line in re.split(r"[\n\r]+|(?<=[.!?])\s+", text) if line.strip()]
    chunks: List[str] = []
    buffer = ""

    for line in raw_lines:
        if NOISE_LINE_REGEX.search(line):
            continue
        cleaned = re.sub(r"^[\-•*◦▪\d.)]+\s*", "", line).strip()
        if len(cleaned) < 4:
            continue
        if len(cleaned) < 30:
            buffer = f"{buffer} {cleaned}".strip() if buffer else cleaned
            if len(buffer) >= 35:
                chunks.append(buffer)
                buffer = ""
        else:
            if buffer:
                chunks.append(f"{buffer}: {cleaned}")
                buffer = ""
            else:
                chunks.append(cleaned)

    if buffer and len(buffer) >= 15:
        chunks.append(buffer)

    return chunks[:80]


def compute_semantic_similarity(resume_text: str, jd_text: str) -> Tuple[float, str]:
    """
    Compute chunk-level cosine similarity using SentenceTransformer (if enabled)
    or sublinear TF-IDF across meaningful resume/JD chunks.
    """
    resume_chunks = _split_meaningful_chunks(resume_text)
    jd_chunks = _split_meaningful_chunks(jd_text)

    if not resume_chunks or not jd_chunks:
        return 0.0, "empty-input"

    model = _get_sentence_transformer()
    if model is not None:
        try:
            r_emb = model.encode(resume_chunks, normalize_embeddings=True)
            j_emb = model.encode(jd_chunks, normalize_embeddings=True)
            sim_matrix = np.matmul(j_emb, r_emb.T)
            best_per_jd_chunk = np.max(sim_matrix, axis=1)
            score = float(np.mean(best_per_jd_chunk)) * 100.0
            return round(max(0.0, min(100.0, score)), 1), "sentence-transformers-chunked"
        except Exception:
            pass

    try:
        corpus = resume_chunks + jd_chunks
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            norm="l2",
            max_features=4000,
        )
        tfidf = vectorizer.fit_transform(corpus)
        r_mat = tfidf[: len(resume_chunks)]
        j_mat = tfidf[len(resume_chunks) :]
        sim_matrix = cosine_similarity(j_mat, r_mat)
        best_per_jd_chunk = np.max(sim_matrix, axis=1)
        # Scale TF-IDF chunk max-similarity gently without artificial inflation
        raw_mean = float(np.mean(best_per_jd_chunk))
        return round(max(0.0, min(100.0, raw_mean * 100.0)), 1), "tfidf-chunked-cosine"
    except Exception:
        return 0.0, "fallback"


def _extract_jd_keywords(jd_text: str, jd_skills: Set[str], top_n: int = 20) -> List[str]:
    """
    Extract clean, deduplicated technical & domain keywords from the JD.
    Preserves canonical skills and avoids random/misspelled words.
    """
    seen_lower: Set[str] = set()
    keywords: List[str] = []

    # 1. Always prioritize canonical skills detected in JD
    for skill in sorted(jd_skills):
        low = skill.lower()
        if low not in seen_lower:
            seen_lower.add(low)
            keywords.append(skill)

    # 2. Add frequent clean domain terms (appearing >= 2 times or capitalized tech terms)
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{2,}\b", jd_text)
    freq: Dict[str, int] = {}
    casing_map: Dict[str, str] = {}

    for tok in tokens:
        low = tok.lower().strip(".-")
        if (
            len(low) < 3
            or low in ENGLISH_STOP_WORDS
            or low in GENERIC_FILLER_WORDS
            or low in seen_lower
            or low.isdigit()
        ):
            continue
        freq[low] = freq.get(low, 0) + 1
        if low not in casing_map or tok[0].isupper():
            casing_map[low] = tok

    ranked = sorted(freq.items(), key=lambda x: (-x[1], x[0]))
    for low, count in ranked:
        if len(keywords) >= top_n:
            break
        # Require either frequency >= 2 or uppercase/technical acronym/mixed-case
        orig = casing_map[low]
        is_tech_like = any(ch.isupper() for ch in orig) or any(ch in orig for ch in "+#.")
        if count >= 2 or is_tech_like:
            seen_lower.add(low)
            keywords.append(orig)

    return keywords[:top_n]


def _find_partial_matches(
    missing_skills: List[str],
    resume_all_skills: Set[str],
) -> List[Dict[str, str]]:
    """Identify legitimate related-but-non-equivalent skills without counting them as full matches."""
    partials: List[Dict[str, str]] = []
    for missing in missing_skills:
        candidates = RELATED_SKILLS_MAP.get(missing, [])
        for related, reason in candidates:
            if related in resume_all_skills:
                partials.append({
                    "required": missing,
                    "related_found": related,
                    "reason": reason,
                })
                break
    return partials


def analyze_resume_against_jd(
    resume_text: str,
    parsed_resume: Dict[str, Any],
    jd_text: str,
) -> Dict[str, Any]:
    """
    Transparent, deterministic ATS & Job Match scoring:
    - Skills Match: 45%
    - Semantic Similarity: 25%
    - Keyword Coverage: 15%
    - Experience & Structure: 15%
    """
    # Always extract fresh skills from resume_text so taxonomy updates apply immediately
    fresh_tech = set(extract_technical_skills(resume_text))
    fresh_soft = set(extract_soft_skills(resume_text))
    categorized_resume = extract_categorized_skills(resume_text)

    resume_tech: Set[str] = fresh_tech | set(parsed_resume.get("technical_skills", []))
    resume_soft: Set[str] = fresh_soft | set(parsed_resume.get("soft_skills", []))
    resume_all_skills = resume_tech | resume_soft

    jd_tech: Set[str] = set(extract_technical_skills(jd_text))
    jd_soft: Set[str] = set(extract_soft_skills(jd_text))
    jd_all_skills = jd_tech | jd_soft

    if jd_all_skills:
        matched_skills = sorted(resume_all_skills & jd_all_skills)
        missing_skills = sorted(jd_all_skills - resume_all_skills)
        skills_match_score = round((len(matched_skills) / len(jd_all_skills)) * 100.0, 1)
    else:
        matched_skills = []
        missing_skills = []
        skills_match_score = 0.0

    partial_skills = _find_partial_matches(missing_skills, resume_all_skills)

    semantic_similarity_score, similarity_engine = compute_semantic_similarity(resume_text, jd_text)

    # Keyword coverage
    jd_keywords = _extract_jd_keywords(jd_text, jd_all_skills, top_n=20)
    resume_lower = resume_text.lower()
    matched_keywords: List[str] = []
    missing_keywords: List[str] = []
    for kw in jd_keywords:
        if kw in resume_all_skills or re.search(rf"(?<![a-z0-9]){re.escape(kw.lower())}(?![a-z0-9])", resume_lower):
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)

    keyword_coverage_score = (
        round((len(matched_keywords) / len(jd_keywords)) * 100.0, 1) if jd_keywords else 0.0
    )

    # Experience & section completeness
    sections = set(parsed_resume.get("sections_detected", []))
    section_points = 0.0
    for sec, pts in [("experience", 30.0), ("education", 20.0), ("skills", 20.0), ("projects", 15.0)]:
        if sec in sections:
            section_points += pts

    req_years_matches = [int(m.group(1)) for m in EXPERIENCE_REQ_REGEX.finditer(jd_text) if int(m.group(1)) <= 30]
    req_years = float(max(req_years_matches)) if req_years_matches else 0.0
    cand_years = float(parsed_resume.get("estimated_years_experience", 0.0))

    if req_years > 0:
        ratio = min(1.0, cand_years / req_years)
        exp_alignment = ratio * 15.0
    else:
        exp_alignment = 15.0 if (cand_years > 0 or "experience" in sections) else 5.0

    experience_score = round(min(100.0, section_points + exp_alignment), 1)

    overall_score = round(
        (skills_match_score * 0.45)
        + (semantic_similarity_score * 0.25)
        + (keyword_coverage_score * 0.15)
        + (experience_score * 0.15),
        1,
    )

    # Evidence-based Strengths & Weaknesses (never invent metrics or skills)
    strengths: List[str] = []
    weaknesses: List[str] = []

    matched_langs = [s for s in categorized_resume["programming_languages"] if s in matched_skills]
    matched_frameworks = [s for s in categorized_resume["frameworks"] if s in matched_skills]
    matched_dbs = [s for s in categorized_resume["databases"] if s in matched_skills]

    if matched_langs:
        strengths.append(f"{', '.join(matched_langs)} programming experience is demonstrated.")
    if matched_frameworks:
        strengths.append(f"Relevant framework experience is present ({', '.join(matched_frameworks)}).")
    if matched_dbs:
        strengths.append(f"Database experience is demonstrated ({', '.join(matched_dbs)}).")
    if "projects" in sections or parsed_resume.get("projects"):
        strengths.append("Relevant academic or personal projects are included.")
    if "experience" in sections or parsed_resume.get("experience"):
        strengths.append("Work experience section is clearly structured.")
    if parsed_resume.get("certifications"):
        strengths.append("Relevant certifications are listed.")

    # Check for genuine measurable metrics in experience/project lines only
    exp_proj_text = "\n".join(
        parsed_resume.get("experience", []) + parsed_resume.get("projects", [])
    )
    has_quant_metrics = bool(QUANT_IMPACT_REGEX.search(exp_proj_text or resume_text))
    if has_quant_metrics and (parsed_resume.get("experience") or parsed_resume.get("projects")):
        strengths.append("Includes concrete quantitative results in project or experience descriptions.")

    for missing in missing_skills[:6]:
        weaknesses.append(f"No {missing} experience found in the resume.")
    if not has_quant_metrics:
        weaknesses.append("No measurable project or work outcomes (e.g., %, scale, latency) were detected.")
    if req_years > 0 and cand_years < req_years:
        weaknesses.append(
            f"Estimated experience (~{cand_years:.0f} yrs) is below the job's stated {req_years:.0f}+ years."
        )
    if not jd_all_skills:
        weaknesses.append("The job description contained very few specific technical skills to match against.")

    formula_explanation = (
        f"Overall Score ({overall_score}%) = "
        f"({skills_match_score}% × 0.45) + "
        f"({semantic_similarity_score}% × 0.25) + "
        f"({keyword_coverage_score}% × 0.15) + "
        f"({experience_score}% × 0.15)"
    )

    score_breakdown = {
        "weights": {
            "skills_match": 0.45,
            "semantic_similarity": 0.25,
            "keyword_coverage": 0.15,
            "experience_and_structure": 0.15,
        },
        "formula_explanation": formula_explanation,
        "similarity_engine": similarity_engine,
        "jd_skills_detected": sorted(jd_all_skills),
        "matched_skills_count": len(matched_skills),
        "total_required_skills": len(jd_all_skills),
        "partial_skills": partial_skills,
        "extracted_resume_skills": sorted(resume_all_skills),
        "matched_keywords": matched_keywords[:15],
        "missing_keywords": missing_keywords[:15],
        "required_years_detected": req_years,
        "candidate_years_estimated": cand_years,
    }

    return {
        "overall_score": overall_score,
        "skills_match_score": skills_match_score,
        "semantic_similarity_score": semantic_similarity_score,
        "keyword_coverage_score": keyword_coverage_score,
        "experience_score": experience_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "partial_skills": partial_skills,
        "extracted_resume_skills": sorted(resume_all_skills),
        "strengths": strengths or ["Resume contains readable contact and background details."],
        "weaknesses": weaknesses or ["No major skill gaps detected for the listed requirements."],
        "score_breakdown": score_breakdown,
    }
