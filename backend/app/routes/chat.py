from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.analysis_result import AnalysisResult
from app.models.resume import Resume
from app.models.user import User
from app.schemas.analysis import ChatRequest, ChatResponse
from app.services.chatbot import generate_chat_response

router = APIRouter(prefix="/api/chat", tags=["AI Coach Chat"])


@router.post("/assist", response_model=ChatResponse)
async def chat_assist(
    payload: ChatRequest,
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

    analysis_context = None
    if payload.analysis_id is not None:
        analysis = (
            db.query(AnalysisResult)
            .options(joinedload(AnalysisResult.job_description))
            .filter(
                AnalysisResult.id == payload.analysis_id,
                AnalysisResult.user_id == current_user.id,
            )
            .first()
        )
        if analysis:
            analysis_context = {
                "job_title": analysis.job_description.job_title,
                "overall_score": analysis.overall_score,
                "matched_skills": analysis.matched_skills,
                "missing_skills": analysis.missing_skills,
                "score_breakdown": analysis.score_breakdown,
            }

    result = await generate_chat_response(
        user_message=payload.message,
        resume_text=resume.extracted_text,
        parsed_resume=resume.parsed_data or {},
        analysis_context=analysis_context,
        history=[m.model_dump() for m in payload.history],
    )
    return ChatResponse(**result)
