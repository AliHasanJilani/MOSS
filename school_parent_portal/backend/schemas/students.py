"""Student API schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from backend.models.enums import Gender


class StudentCreate(BaseModel):
    school_id: UUID
    admission_number: str = Field(min_length=1, max_length=50)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    gender: Optional[Gender] = None
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = Field(None, max_length=10)
    aadhar_last4: Optional[str] = Field(None, min_length=4, max_length=4)
    is_rte: bool = False
    status: str = "active"


class StudentUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    gender: Optional[Gender] = None
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = Field(None, max_length=10)
    aadhar_last4: Optional[str] = Field(None, min_length=4, max_length=4)
    is_rte: Optional[bool] = None
    status: Optional[str] = None


class StudentRead(BaseModel):
    id: UUID
    school_id: UUID
    admission_number: str
    first_name: str
    last_name: str
    gender: Optional[Gender] = None
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = None
    aadhar_last4: Optional[str] = None
    is_rte: bool
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
