from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class ParsedResumeData(BaseModel):
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    technical_skills: List[str] = []
    soft_skills: List[str] = []
    education: List[str] = []
    experience: List[str] = []
    projects: List[str] = []
    certifications: List[str] = []
    estimated_years_experience: float = 0.0
    sections_detected: List[str] = []


class ResumeSummary(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    parsed_data: Optional[Dict[str, Any]] = None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ResumeDetail(ResumeSummary):
    extracted_text: str


class ResumeUpdate(BaseModel):
    extracted_text: str

