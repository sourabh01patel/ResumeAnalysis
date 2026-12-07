import fitz
from app.services.matcher import analyze_resume_against_jd, compute_semantic_similarity
from app.services.nlp_extractor import extract_resume_entities

JD_TEXT = (
    "We are hiring a Python Backend Engineer.\n"
    "Required Skills: Python, FastAPI, Flask, Django, RESTful API, MySQL, PostgreSQL, Docker, Git, Pytest.\n"
    "Responsibilities: Build scalable backend services, design database schemas, and maintain high code quality."
)


def _assert_weighted_formula(result: dict):
    expected = round(
        (result["skills_match_score"] * 0.45)
        + (result["semantic_similarity_score"] * 0.25)
        + (result["keyword_coverage_score"] * 0.15)
        + (result["experience_score"] * 0.15),
        1,
    )
    assert result["overall_score"] == expected


def test_case_1_all_required_skills():
    resume_text = (
        "Alice Dev\nalice@example.com\nSummary\nBackend Engineer.\n"
        "Skills\nPython, FastAPI, Flask, Django, REST API, MySQL, PostgreSQL, Docker, Git, Pytest\n"
        "Experience\nSoftware Engineer (2021 - Present) - Built REST APIs with FastAPI and Docker, cutting latency by 30%.\n"
        "Projects\nAPI Platform - Deployed microservices with PostgreSQL.\n"
        "Education\nB.S. Computer Science"
    )
    parsed = extract_resume_entities(resume_text)
    res = analyze_resume_against_jd(resume_text, parsed, JD_TEXT)

    assert res["skills_match_score"] == 100.0
    assert res["missing_skills"] == []
    assert res["partial_skills"] == []
    assert "Python" in res["matched_skills"]
    assert "FastAPI" in res["matched_skills"]
    assert "PostgreSQL" in res["matched_skills"]
    _assert_weighted_formula(res)


def test_case_2_partial_matching_skills_exact_percentage():
    # 5 of 10 JD skills present -> must be 50.0%, never 100%
    resume_text = (
        "Bob Engineer\nbob@example.com\n"
        "Skills\nPython, Flask, MySQL, REST API, Git\n"
        "Experience\nBackend Developer (2022 - 2025) - Developed Flask services backed by MySQL.\n"
        "Education\nB.Tech Computer Science"
    )
    parsed = extract_resume_entities(resume_text)
    res = analyze_resume_against_jd(resume_text, parsed, JD_TEXT)

    assert res["skills_match_score"] == 50.0
    assert set(res["matched_skills"]) == {"Python", "Flask", "MySQL", "REST API", "Git"}
    assert set(res["missing_skills"]) == {"FastAPI", "Django", "PostgreSQL", "Docker", "Pytest"}
    # No measurable metrics in resume -> must NOT claim measurable impact metrics in strengths
    assert not any("quantitative" in s.lower() or "measurable" in s.lower() for s in res["strengths"])
    _assert_weighted_formula(res)


def test_case_3_no_matching_skills():
    resume_text = (
        "Carol Designer\ncarol@example.com\n"
        "Skills\nFigma, Photoshop, Illustrator, Communication\n"
        "Experience\nUI/UX Designer (2020 - 2024) - Created wireframes and brand guidelines.\n"
        "Education\nB.A. Graphic Design"
    )
    parsed = extract_resume_entities(resume_text)
    res = analyze_resume_against_jd(resume_text, parsed, JD_TEXT)

    assert res["skills_match_score"] == 0.0
    assert res["matched_skills"] == []
    assert len(res["missing_skills"]) == 10
    _assert_weighted_formula(res)


def test_case_4_related_but_non_equivalent_skills():
    # Has Flask & MySQL & Docker, but JD asks for FastAPI & PostgreSQL & Kubernetes
    jd = "Required: FastAPI, PostgreSQL, Kubernetes."
    resume_text = (
        "Dave Ops\ndave@example.com\n"
        "Skills\nPython, Flask, MySQL, Docker\n"
        "Experience\nDeveloper (2021 - 2024) - Built Flask apps with MySQL and Docker.\n"
        "Education\nB.S. Software Engineering"
    )
    parsed = extract_resume_entities(resume_text)
    res = analyze_resume_against_jd(resume_text, parsed, jd)

    assert res["skills_match_score"] == 0.0
    assert res["matched_skills"] == []
    assert set(res["missing_skills"]) == {"FastAPI", "PostgreSQL", "Kubernetes"}
    partial_reqs = {p["required"]: p["related_found"] for p in res["partial_skills"]}
    assert partial_reqs["FastAPI"] == "Flask"
    assert partial_reqs["PostgreSQL"] == "MySQL"
    assert partial_reqs["Kubernetes"] == "Docker"
    _assert_weighted_formula(res)


def test_case_5_empty_and_invalid_pdf_handling(client):
    sim, engine = compute_semantic_similarity("", JD_TEXT)
    assert sim == 0.0
    assert engine == "empty-input"

    # Register & upload blank PDF -> must return 422
    reg = client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": "case5@example.com", "password": "Password123"},
    )
    token = reg.json()["access_token"]
    doc = fitz.open()
    doc.new_page()
    blank_pdf = doc.tobytes()

    resp = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("blank.pdf", blank_pdf, "application/pdf")},
    )
    assert resp.status_code == 422
