from collections import Counter
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.analysis_result import AnalysisResult
from app.models.job_description import JobDescription
from app.models.resume import Resume
from app.models.user import User
from app.schemas.analysis import (
    AnalysisHistoryItem,
    AnalysisRequest,
    AnalysisResponse,
    DashboardStatsResponse,
)
from app.services.matcher import analyze_resume_against_jd
from app.services.recommender import generate_recommendations

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


def _to_analysis_response(analysis: AnalysisResult) -> AnalysisResponse:
    breakdown = analysis.score_breakdown or {}
    parsed = analysis.resume.parsed_data or {}
    extracted_skills = breakdown.get("extracted_resume_skills") or sorted(
        set(parsed.get("technical_skills", [])) | set(parsed.get("soft_skills", []))
    )
    return AnalysisResponse(
        id=analysis.id,
        resume_id=analysis.resume_id,
        resume_filename=analysis.resume.filename,
        job_description_id=analysis.job_description_id,
        job_title=analysis.job_description.job_title,
        job_description_text=analysis.job_description.description,
        overall_score=analysis.overall_score,
        metrics={
            "skills_match": analysis.skills_match_score,
            "semantic_similarity": analysis.semantic_similarity_score,
            "keyword_coverage": analysis.keyword_coverage_score,
            "experience_structure": analysis.experience_score,
        },
        skills_match_score=analysis.skills_match_score,
        semantic_similarity_score=analysis.semantic_similarity_score,
        keyword_coverage_score=analysis.keyword_coverage_score,
        experience_score=analysis.experience_score,
        matched_skills=analysis.matched_skills,
        missing_skills=analysis.missing_skills,
        partial_skills=breakdown.get("partial_skills", []),
        extracted_resume_skills=extracted_skills,
        strengths=analysis.strengths,
        weaknesses=analysis.weaknesses,
        recommendations=analysis.recommendations,
        score_breakdown=breakdown,
        parsed_resume=parsed,
        created_at=analysis.created_at,
    )


@router.post("/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_resume(
    payload: AnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    jd = JobDescription(
        user_id=current_user.id,
        job_title=payload.job_title.strip(),
        description=payload.job_description.strip(),
    )
    db.add(jd)
    db.flush()

    parsed_resume = resume.parsed_data or {}
    match_result = analyze_resume_against_jd(
        resume_text=resume.extracted_text,
        parsed_resume=parsed_resume,
        jd_text=jd.description,
    )
    recommendations = await generate_recommendations(
        resume_text=resume.extracted_text,
        parsed_resume=parsed_resume,
        match_result=match_result,
        job_title=jd.job_title,
        jd_text=jd.description,
    )

    analysis = AnalysisResult(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=jd.id,
        overall_score=match_result["overall_score"],
        skills_match_score=match_result["skills_match_score"],
        semantic_similarity_score=match_result["semantic_similarity_score"],
        keyword_coverage_score=match_result["keyword_coverage_score"],
        experience_score=match_result["experience_score"],
        matched_skills=match_result["matched_skills"],
        missing_skills=match_result["missing_skills"],
        strengths=match_result["strengths"],
        weaknesses=match_result["weaknesses"],
        recommendations=recommendations,
        score_breakdown=match_result["score_breakdown"],
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return _to_analysis_response(analysis)


@router.get("/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    analyses = (
        db.query(AnalysisResult)
        .options(joinedload(AnalysisResult.resume), joinedload(AnalysisResult.job_description))
        .filter(AnalysisResult.user_id == current_user.id)
        .order_by(AnalysisResult.created_at.desc())
        .all()
    )

    total_resumes = len(resumes)
    total_analyses = len(analyses)
    avg_score = round(sum(a.overall_score for a in analyses) / total_analyses, 1) if analyses else 0.0
    highest_score = round(max((a.overall_score for a in analyses), default=0.0), 1)

    recent_analyses = [
        AnalysisHistoryItem(
            id=a.id,
            resume_id=a.resume_id,
            resume_filename=a.resume.filename,
            job_title=a.job_description.job_title,
            overall_score=a.overall_score,
            skills_match_score=a.skills_match_score,
            matched_skills_count=len(a.matched_skills or []),
            missing_skills_count=len(a.missing_skills or []),
            created_at=a.created_at,
        )
        for a in analyses[:5]
    ]

    skill_counts: Counter = Counter()
    for r in resumes:
        parsed = r.parsed_data or {}
        for s in parsed.get("technical_skills", []):
            skill_counts[s] += 1
    skills_distribution = [
        {"skill": skill, "count": count}
        for skill, count in skill_counts.most_common(8)
    ]

    score_trend = [
        {
            "label": f"#{a.id} {a.job_description.job_title[:14]}",
            "overall_score": a.overall_score,
            "skills_match": a.skills_match_score,
        }
        for a in reversed(analyses[:8])
    ]

    top_recommendations = analyses[0].recommendations[:4] if analyses else []

    return DashboardStatsResponse(
        total_resumes=total_resumes,
        total_analyses=total_analyses,
        average_score=avg_score,
        highest_score=highest_score,
        recent_analyses=recent_analyses,
        skills_distribution=skills_distribution,
        score_trend=score_trend,
        top_recommendations=top_recommendations,
    )


@router.get("/history", response_model=List[AnalysisHistoryItem])
def get_analysis_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analyses = (
        db.query(AnalysisResult)
        .options(joinedload(AnalysisResult.resume), joinedload(AnalysisResult.job_description))
        .filter(AnalysisResult.user_id == current_user.id)
        .order_by(AnalysisResult.created_at.desc())
        .all()
    )
    return [
        AnalysisHistoryItem(
            id=a.id,
            resume_id=a.resume_id,
            resume_filename=a.resume.filename,
            job_title=a.job_description.job_title,
            overall_score=a.overall_score,
            skills_match_score=a.skills_match_score,
            matched_skills_count=len(a.matched_skills or []),
            missing_skills_count=len(a.missing_skills or []),
            created_at=a.created_at,
        )
        for a in analyses
    ]


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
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
            detail="Analysis result not found.",
        )
    return _to_analysis_response(analysis)


@router.delete("/{analysis_id}", status_code=status.HTTP_200_OK)
def delete_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.id == analysis_id, AnalysisResult.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis result not found.",
        )
    db.delete(analysis)
    db.commit()
    return {"message": "Analysis record deleted."}


@router.post("/{analysis_id}/reanalyze", response_model=AnalysisResponse)
async def reanalyze_existing(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Re-run matching & recommendations after the user edits their resume."""
    analysis = (
        db.query(AnalysisResult)
        .options(joinedload(AnalysisResult.resume), joinedload(AnalysisResult.job_description))
        .filter(AnalysisResult.id == analysis_id, AnalysisResult.user_id == current_user.id)
        .first()
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis result not found.",
        )

    resume = analysis.resume
    jd = analysis.job_description
    parsed_resume = resume.parsed_data or {}

    match_result = analyze_resume_against_jd(
        resume_text=resume.extracted_text,
        parsed_resume=parsed_resume,
        jd_text=jd.description,
    )
    recommendations = await generate_recommendations(
        resume_text=resume.extracted_text,
        parsed_resume=parsed_resume,
        match_result=match_result,
        job_title=jd.job_title,
        jd_text=jd.description,
    )

    analysis.overall_score = match_result["overall_score"]
    analysis.skills_match_score = match_result["skills_match_score"]
    analysis.semantic_similarity_score = match_result["semantic_similarity_score"]
    analysis.keyword_coverage_score = match_result["keyword_coverage_score"]
    analysis.experience_score = match_result["experience_score"]
    analysis.matched_skills = match_result["matched_skills"]
    analysis.missing_skills = match_result["missing_skills"]
    analysis.strengths = match_result["strengths"]
    analysis.weaknesses = match_result["weaknesses"]
    analysis.recommendations = recommendations
    analysis.score_breakdown = match_result["score_breakdown"]

    db.commit()
    db.refresh(analysis)
    return _to_analysis_response(analysis)
