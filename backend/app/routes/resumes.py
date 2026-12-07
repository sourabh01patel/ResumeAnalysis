from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import ResumeDetail, ResumeSummary, ResumeUpdate
from app.services.file_parser import parse_resume_file
from app.services.nlp_extractor import extract_resume_entities
from app.utils.file_storage import sanitize_filename, save_uploaded_file, secure_delete_file

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeSummary, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    safe_name = sanitize_filename(file.filename or "resume")
    file_bytes = await file.read()

    file_type, extracted_text = parse_resume_file(safe_name, file_bytes)
    parsed_data = extract_resume_entities(extracted_text)
    stored_filename = save_uploaded_file(file_bytes, safe_name)

    resume = Resume(
        user_id=current_user.id,
        filename=safe_name,
        stored_filename=stored_filename,
        file_type=file_type,
        file_size=len(file_bytes),
        extracted_text=extracted_text,
        parsed_data=parsed_data,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.put("/{resume_id}", response_model=ResumeDetail)
def update_resume_text(
    resume_id: int,
    payload: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    cleaned_text = payload.extracted_text.strip()
    if len(cleaned_text) < 40:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Resume text must be at least 40 characters.",
        )

    resume.extracted_text = cleaned_text
    resume.parsed_data = extract_resume_entities(cleaned_text)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=List[ResumeSummary])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return resume


@router.put("/{resume_id}", response_model=ResumeDetail)
def update_resume_text(
    resume_id: int,
    payload: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    cleaned_text = payload.extracted_text.strip()
    if len(cleaned_text) < 40:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Resume text must be at least 40 characters.",
        )

    resume.extracted_text = cleaned_text
    resume.parsed_data = extract_resume_entities(cleaned_text)
    db.commit()
    db.refresh(resume)
    return resume


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    secure_delete_file(resume.stored_filename)
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted securely."}
