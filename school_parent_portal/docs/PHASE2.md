# Phase 2 — Authentication

## Features

- JWT access + refresh tokens (`backend/auth/tokens.py`)
- bcrypt password hashing
- Login / logout / refresh
- Forgot + reset password (dev/test returns raw token; email in Phase 6)
- Email verification
- Remember-me (longer refresh TTL)
- Session timeout via `login_sessions.last_seen_at`
- RBAC dependency `require_roles(...)`
- Seed script for Super Admin, School Admin, Teacher, Parent

## API (prefix `/api/v1`)

| Method | Path | Auth |
|---|---|---|
| POST | `/auth/login` | No |
| POST | `/auth/refresh` | No |
| POST | `/auth/logout` | Optional bearer |
| POST | `/auth/forgot-password` | No |
| POST | `/auth/reset-password` | No |
| POST | `/auth/verify-email` | No |
| GET | `/auth/me` | Bearer |
| GET | `/auth/session` | Bearer |

## Seed

```bash
# Requires PostgreSQL with migrations applied
set DATABASE_URL=postgresql+psycopg://...
python -m backend.scripts.seed_auth
```

Default password for seeded users: `ChangeMe123!`

| Email | Role |
|---|---|
| superadmin@portal.local | super_admin |
| admin@demo.school | school_admin |
| teacher@demo.school | teacher |
| parent@demo.school | parent |

## Tests

```bash
pytest tests/test_auth.py -q
```
