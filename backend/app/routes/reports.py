from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.analysis_result import AnalysisResult
from app.models.user import User
from app.services.pdf_report import generate_analysis_pdf

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/{analysis_id}/pdf")
def download_analysis_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(AnalysisResult)
        .options(joinedload(AnalysisResult.resume), joinedload(AnalysisResult.job_description))
        .filter(AnalysisResult.id == analysis_id, AnalysisResult.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis report not found.",
        )

    pdf_bytes = generate_analysis_pdf(
        {
            "resume_filename": analysis.resume.filename,
            "job_title": analysis.job_description.job_title,
            "overall_score": analysis.overall_score,
            "skills_match_score": analysis.skills_match_score,
            "semantic_similarity_score": analysis.semantic_similarity_score,
            "keyword_coverage_score": analysis.keyword_coverage_score,
            "experience_score": analysis.experience_score,
            "matched_skills": analysis.matched_skills,
            "missing_skills": analysis.missing_skills,
            "strengths": analysis.strengths,
            "weaknesses": analysis.weaknesses,
            "recommendations": analysis.recommendations,
            "created_at": analysis.created_at,
        }
    )

    filename = f"resume_analysis_{analysis.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
