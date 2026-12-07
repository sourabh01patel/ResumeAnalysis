import io
from docx import Document
import fitz  # PyMuPDF


def _make_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Jane Doe\n"
        "jane.doe@example.com | +1 555-234-5678\n\n"
        "Summary\n"
        "Senior Python Backend Engineer with 5 years of experience building FastAPI and MySQL APIs.\n\n"
        "Skills\n"
        "Python, FastAPI, SQL, MySQL, Docker, Git, React, TypeScript, Pytest, Problem Solving, Leadership\n\n"
        "Experience\n"
        "Backend Engineer, Acme Corp (2021 - Present)\n"
        "- Built REST APIs with FastAPI and MySQL reducing latency by 35%.\n"
        "- Deployed containerized services with Docker and CI/CD.\n\n"
        "Projects\n"
        "AI Resume Analyzer\n"
        "- Implemented NLP skill extraction serving 500 users.\n\n"
        "Education\n"
        "B.S. in Computer Science, State University (2020)\n\n"
        "Certifications\n"
        "AWS Certified Developer\n"
    )
    page.insert_text((50, 50), text)
    return doc.tobytes()


def _make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("John Smith")
    doc.add_paragraph("john.smith@example.com | 555-987-6543")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, Django, PostgreSQL, Docker, React, Communication")
    doc.add_paragraph("Experience")
    doc.add_paragraph("Software Engineer (2022 - 2025) - Built scalable web APIs.")
    doc.add_paragraph("Education")
    doc.add_paragraph("B.Tech in Information Technology")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


def _make_blank_pdf_bytes() -> bytes:
    doc = fitz.open()
    doc.new_page()
    return doc.tobytes()


def test_health_check(client):
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["status"] == "ok"

    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_full_auth_resume_analysis_and_pdf_flow(client):
    # 1. Register user A
    reg = client.post(
        "/api/auth/register",
        json={"name": "Jane Doe", "email": "jane@example.com", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201
    token_a = reg.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 2. Login user A
    login = client.post(
        "/api/auth/login",
        json={"email": "jane@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200

    # 3. Get /me
    me = client.get("/api/auth/me", headers=headers_a)
    assert me.status_code == 200
    assert me.json()["email"] == "jane@example.com"

    # 4. Upload invalid / scanned PDF -> 422
    blank_pdf = _make_blank_pdf_bytes()
    bad_upload = client.post(
        "/api/resumes/upload",
        headers=headers_a,
        files={"file": ("scanned.pdf", blank_pdf, "application/pdf")},
    )
    assert bad_upload.status_code == 422

    # 5. Upload valid PDF
    pdf_bytes = _make_sample_pdf_bytes()
    up_pdf = client.post(
        "/api/resumes/upload",
        headers=headers_a,
        files={"file": ("jane_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_pdf.status_code == 201
    resume_id = up_pdf.json()["id"]
    parsed = up_pdf.json()["parsed_data"]
    assert "Python" in parsed["technical_skills"]
    assert "FastAPI" in parsed["technical_skills"]
    assert parsed["email"] == "jane.doe@example.com"

    # 6. Upload valid DOCX
    docx_bytes = _make_sample_docx_bytes()
    up_docx = client.post(
        "/api/resumes/upload",
        headers=headers_a,
        files={
            "file": (
                "john_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up_docx.status_code == 201
    docx_id = up_docx.json()["id"]

    # 7. Analyze PDF resume against Job Description
    jd_payload = {
        "resume_id": resume_id,
        "job_title": "Senior Python FastAPI Engineer",
        "job_description": (
            "We are looking for a Senior Python Engineer with 4+ years of experience in FastAPI, "
            "MySQL, Docker, Kubernetes, AWS, and React. Strong Problem Solving and Communication skills required."
        ),
    }
    analysis_res = client.post("/api/analysis/analyze", headers=headers_a, json=jd_payload)
    assert analysis_res.status_code == 201
    analysis_data = analysis_res.json()
    analysis_id = analysis_data["id"]
    assert 0 <= analysis_data["overall_score"] <= 100
    assert "Python" in analysis_data["matched_skills"]
    assert "Kubernetes" in analysis_data["missing_skills"]
    assert len(analysis_data["recommendations"]) > 0

    # 8. Dashboard & History
    dash = client.get("/api/analysis/dashboard", headers=headers_a)
    assert dash.status_code == 200
    assert dash.json()["total_resumes"] == 2
    assert dash.json()["total_analyses"] == 1

    history = client.get("/api/analysis/history", headers=headers_a)
    assert history.status_code == 200
    assert len(history.json()) == 1

    # 9. AI Coach Chatbot & Same-Platform Resume Edit + Re-analyze
    chat_res = client.post(
        "/api/chat/assist",
        headers=headers_a,
        json={
            "resume_id": resume_id,
            "analysis_id": analysis_id,
            "message": "How do I fix missing skills?",
            "history": [],
        },
    )
    assert chat_res.status_code == 200
    assert "reply" in chat_res.json()

    updated_resume = client.put(
        f"/api/resumes/{resume_id}",
        headers=headers_a,
        json={
            "extracted_text": (
                "Jane Doe\njane.doe@example.com\nSummary\nSenior Python Engineer.\n"
                "Skills\nPython, FastAPI, MySQL, Docker, Kubernetes, AWS, React\n"
                "Experience\nBackend Engineer (2021 - Present) - Built APIs.\n"
                "Education\nB.S. Computer Science"
            )
        },
    )
    assert updated_resume.status_code == 200
    assert "Kubernetes" in updated_resume.json()["parsed_data"]["technical_skills"]

    reanalyzed = client.post(f"/api/analysis/{analysis_id}/reanalyze", headers=headers_a)
    assert reanalyzed.status_code == 200
    assert reanalyzed.json()["skills_match_score"] >= analysis_data["skills_match_score"]

    # 10. Download PDF Report
    pdf_report = client.get(f"/api/reports/{analysis_id}/pdf", headers=headers_a)
    assert pdf_report.status_code == 200
    assert pdf_report.headers["content-type"] == "application/pdf"
    assert pdf_report.content.startswith(b"%PDF")

    # 10. Authorization isolation: User B cannot access User A's resume or analysis
    reg_b = client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "BobPassword123"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    assert client.get(f"/api/resumes/{resume_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/analysis/{analysis_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/reports/{analysis_id}/pdf", headers=headers_b).status_code == 404

    # 11. Delete analysis and resumes
    assert client.delete(f"/api/analysis/{analysis_id}", headers=headers_a).status_code == 200
    assert client.delete(f"/api/resumes/{resume_id}", headers=headers_a).status_code == 200
    assert client.delete(f"/api/resumes/{docx_id}", headers=headers_a).status_code == 200
