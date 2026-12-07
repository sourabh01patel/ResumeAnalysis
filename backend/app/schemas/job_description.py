from datetime import datetime
from pydantic import BaseModel, Field


class JobDescriptionCreate(BaseModel):
    job_title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=30, max_length=30000)


class JobDescriptionResponse(BaseModel):
    id: int
    job_title: str
    description: str
    created_at: datetime

    model_config = {"from_attributes": True}
