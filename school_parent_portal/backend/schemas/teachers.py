"""Teacher profile API schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class TeacherCreate(BaseModel):
    school_id: UUID
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=30)
    employee_code: Optional[str] = Field(None, max_length=50)
    designation: Optional[str] = Field(None, max_length=100)
    qualification: Optional[str] = Field(None, max_length=255)
    joining_date: Optional[date] = None
    is_class_teacher: bool = False


class TeacherUpdate(BaseModel):
    employee_code: Optional[str] = Field(None, max_length=50)
    designation: Optional[str] = Field(None, max_length=100)
    qualification: Optional[str] = Field(None, max_length=255)
    joining_date: Optional[date] = None
    is_class_teacher: Optional[bool] = None
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=30)


class TeacherRead(BaseModel):
    id: UUID
    school_id: UUID
    user_id: UUID
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    employee_code: Optional[str] = None
    designation: Optional[str] = None
    qualification: Optional[str] = None
    joining_date: Optional[date] = None
    is_class_teacher: bool
    created_at: datetime
    updated_at: datetime
