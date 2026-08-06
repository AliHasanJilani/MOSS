# Phase 4 — FastAPI platform + Students API

## Platform

- `Page` / pagination helpers (`backend/schemas/common.py`, `backend/utils/pagination.py`)
- Shared AppError → HTTP mapping
- JWT + RBAC on domain routes
- OpenAPI at `/docs`

## Students module (`/api/v1/students`)

| Method | Path | Roles |
|---|---|---|
| GET | `/students` | school_admin, teacher, super_admin |
| GET | `/students/{id}` | same |
| POST | `/students` | school_admin, super_admin |
| PATCH | `/students/{id}` | school_admin, super_admin |
| DELETE | `/students/{id}` | school_admin, super_admin (soft delete) |

Supports `page`, `page_size`, `sort_by`, `sort_dir`, `q`, `school_id`, `status`, `is_rte`.

Streamlit **Students** page lists/creates via the API.
