"""SQLAlchemy list helpers: pagination, sorting, soft-delete filter."""

from __future__ import annotations

from typing import Any, Optional, Sequence, TypeVar

from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.orm import Session

from backend.schemas.common import Page, page_meta

T = TypeVar("T")


def apply_sort(
    stmt: Select[Any],
    model: type,
    sort_by: Optional[str],
    sort_dir: str,
    allowed: Sequence[str],
    default: str = "created_at",
) -> Select[Any]:
    field = sort_by if sort_by in allowed else default
    column = getattr(model, field)
    return stmt.order_by(desc(column) if sort_dir.lower() == "desc" else asc(column))


def paginate(
    session: Session,
    stmt: Select[Any],
    *,
    page: int,
    page_size: int,
) -> tuple[list[Any], int]:
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(session.scalar(count_stmt) or 0)
    offset = (page - 1) * page_size
    items = list(session.scalars(stmt.offset(offset).limit(page_size)).all())
    return items, total


def to_page(
    items: list[T],
    *,
    total: int,
    page: int,
    page_size: int,
) -> Page[T]:
    meta = page_meta(total, page, page_size)
    return Page(items=items, **meta)
