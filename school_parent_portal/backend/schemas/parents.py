"""Parent profile API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class ParentCreate(BaseModel):
    school_id: UUID
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=30)
    occupation: Optional[str] = Field(None, max_length=150)
    address: Optional[str] = None


class ParentUpdate(BaseModel):
    occupation: Optional[str] = Field(None, max_length=150)
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = Field(None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(None, max_length=30)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=30)


class ParentRead(BaseModel):
    id: UUID
    school_id: UUID
    user_id: UUID
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    occupation: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    created_at: datetime
    updated_at: datetime
