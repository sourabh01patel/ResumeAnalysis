import io
from datetime import datetime
from typing import Any, Dict, List
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_analysis_pdf(analysis_data: Dict[str, Any]) -> bytes:
    """Render a structured, professional PDF analysis report using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
    )

    elements: List[Any] = []
    elements.append(Paragraph("AI Resume Analysis Report", title_style))
    created_str = analysis_data.get("created_at", datetime.utcnow())
    if isinstance(created_str, datetime):
        created_str = created_str.strftime("%Y-%m-%d %H:%M UTC")
    elements.append(
        Paragraph(
            f"Resume: <b>{analysis_data['resume_filename']}</b> &nbsp;|&nbsp; "
            f"Target Role: <b>{analysis_data['job_title']}</b> &nbsp;|&nbsp; Date: {created_str}",
            subtitle_style,
        )
    )

    # Score Summary Table
    score_rows = [
        ["Metric", "Score", "Weight"],
        ["Overall Compatibility Score", f"{analysis_data['overall_score']}%", "100%"],
        ["Skills Match", f"{analysis_data['skills_match_score']}%", "45%"],
        ["Semantic Similarity", f"{analysis_data['semantic_similarity_score']}%", "25%"],
        ["Keyword Coverage", f"{analysis_data['keyword_coverage_score']}%", "15%"],
        ["Experience & Structure", f"{analysis_data['experience_score']}%", "15%"],
    ]
    table = Table(score_rows, colWidths=[3.4 * inch, 1.5 * inch, 1.5 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#eef2ff")),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 10))

    # Matched & Missing Skills
    matched = ", ".join(analysis_data.get("matched_skills", [])) or "None detected"
    missing = ", ".join(analysis_data.get("missing_skills", [])) or "None detected"
    elements.append(Paragraph("Skills Alignment", h2_style))
    elements.append(Paragraph(f"<b>Matched Skills:</b> {matched}", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"<b>Missing Skills:</b> {missing}", body_style))

    # Strengths & Weaknesses
    elements.append(Paragraph("Strengths", h2_style))
    for item in analysis_data.get("strengths", []):
        elements.append(Paragraph(f"• {item}", body_style))

    elements.append(Paragraph("Weaknesses & Gaps", h2_style))
    for item in analysis_data.get("weaknesses", []):
        elements.append(Paragraph(f"• {item}", body_style))

    # Actionable Recommendations
    elements.append(Paragraph("Actionable Recommendations", h2_style))
    for rec in analysis_data.get("recommendations", []):
        title = rec.get("title", "Recommendation")
        priority = rec.get("priority", "Medium")
        suggestion = rec.get("suggestion", "")
        elements.append(Paragraph(f"<b>[{priority}] {title}:</b> {suggestion}", body_style))
        elements.append(Spacer(1, 4))

    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "<i>Disclaimer: This report uses a transparent NLP &amp; skill-matching heuristic "
            "for self-assessment and does not represent an actual employer ATS score.</i>",
            subtitle_style,
        )
    )

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
