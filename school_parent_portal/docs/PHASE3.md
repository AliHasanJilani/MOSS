# Phase 3 — Streamlit Frontend

## Features

- Login page wired to `/api/v1/auth/login`
- Session state (tokens, user, remember-me, idle timeout)
- Responsive sidebar navigation for all Phase 5 modules
- Top navigation with role summary
- Light / dark themes (forest-green direction, not purple defaults)
- Dashboard metric cards + Plotly charts (demo series)
- Reusable components: `metric_card`, headers, error/success helpers
- API client (`frontend/services/api_client.py`)

## Run

Terminal 1 — API:

```bash
uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — UI:

```bash
streamlit run frontend/app.py
```

Seed users first (PostgreSQL) so login works against a live API.

## Notes

Module pages are intentional shells until Phase 5 binds CRUD APIs.
Dashboard figures are placeholders.
