# Phase 1 — Project Structure

## Completed

- Folder layout for backend packages (`auth`, `routers`, `services`, `middleware`, `utils`, `config`, `schemas`) and frontend (`pages`, `components`, `assets`)
- Runtime dirs: `uploads/`, `reports/`, `logs/`
- `backend.config.settings.Settings` via pydantic-settings
- Logging (`backend.utils.logging`) with optional JSON + rotating file
- FastAPI factory (`backend.app` / `backend.main`) with `/health`, `/ready`, OpenAPI
- Streamlit stub (`frontend/app.py`) + `.streamlit/config.toml`
- Expanded `.env.example` and `docs/ENVIRONMENT.md`

## Run

```bash
uvicorn backend.main:app --reload
streamlit run frontend/app.py
pytest tests/test_phase1_structure.py -q
```

## Next

Phase 2 — JWT authentication, RBAC, seed users.
