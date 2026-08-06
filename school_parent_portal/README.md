# Smart Parent School Portal

Production-oriented school parent portal: FastAPI + Streamlit + PostgreSQL.

## Status

| Phase | Scope | Status |
|---|---|---|
| Module 1 / DB | 68-table schema, Alembic, ORM | Done |
| Phase 1 | Folders, settings, logging, app startup | Done |
| Phase 2 | JWT auth, RBAC, seed users | Done |
| Phase 3 | Streamlit UI shell + pages | Done |
| Phase 4 | FastAPI CRUD platform + Students | Done |
| Phase 5 | Domain modules (1/20 Students done) | In progress |
| Phases 6–10 | Notifications, reports, Docker, coverage, docs | Pending |

## Layout

```
school_parent_portal/
  backend/
    app.py / main.py     # FastAPI factory + ASGI entry
    database.py          # engine / session helpers
    config/              # pydantic-settings
    models/              # ORM (do not recreate)
    auth/ routers/ services/ middleware/ schemas/ utils/
    alembic/
  frontend/
    app.py               # Streamlit entry
    pages/ components/ assets/
  config/                # pointers to settings
  uploads/ reports/ logs/
  tests/
  docs/
```

## Architecture choices

- Shared schema with `school_id` tenant scoping
- UUID primary keys
- Soft deletion on mutable domain rows; append-only for payments, messages, audit, status history
- Local/S3-ready `file_objects.provider` + `storage_key`

See [docs/DATABASE.md](docs/DATABASE.md) and [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).

## Setup

```bash
cd school_parent_portal
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# edit DATABASE_URL and JWT_SECRET_KEY
```

## Run API

```bash
cd school_parent_portal
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

- Health: http://127.0.0.1:8000/health
- Auth: http://127.0.0.1:8000/api/v1/auth/login
- OpenAPI: http://127.0.0.1:8000/docs

## Seed demo users (PostgreSQL)

```bash
python -m backend.scripts.seed_auth
```

Default password: `ChangeMe123!` — see [docs/PHASE2.md](docs/PHASE2.md).

## Run Streamlit

```bash
cd school_parent_portal
streamlit run frontend/app.py
```

Requires API on port 8000 for login. See [docs/PHASE3.md](docs/PHASE3.md).

## Apply migrations (requires PostgreSQL)

```bash
cd backend
set DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/school_parent_portal
alembic -c alembic.ini upgrade head
```

## Tests

```bash
cd school_parent_portal
pytest -q
```

Schema is frozen — do not recreate tables; extend via new Alembic revisions only.
