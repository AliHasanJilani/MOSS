"""Shared API schemas: pagination and envelopes."""

from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: Optional[str] = None
    sort_dir: str = Field("asc", pattern="^(?i)(asc|desc)$")
    q: Optional[str] = Field(None, description="Free-text search")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


def page_meta(total: int, page: int, page_size: int) -> dict[str, int]:
    pages = max(1, (total + page_size - 1) // page_size) if total else 0
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }
