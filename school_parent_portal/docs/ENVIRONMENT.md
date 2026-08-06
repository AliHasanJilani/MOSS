# Smart Parent School Portal — Environment Variables

Copy `.env.example` to `.env` and adjust values for your machine.

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes (prod) | local Postgres URL | SQLAlchemy URL (`postgresql+psycopg://...`) |
| `DB_POOL_SIZE` | No | `5` | SQLAlchemy pool size |
| `DB_MAX_OVERFLOW` | No | `10` | Pool overflow |
| `DB_POOL_TIMEOUT` | No | `30` | Seconds to wait for a connection |
| `DB_POOL_RECYCLE` | No | `1800` | Recycle connections after N seconds |
| `DB_ECHO` | No | `false` | Echo SQL to logs |
| `APP_NAME` | No | Smart Parent School Portal | Display name |
| `APP_ENV` | No | `development` | `development` / `staging` / `production` / `test` |
| `APP_DEBUG` | No | `false` | FastAPI debug mode |
| `API_PREFIX` | No | `/api/v1` | REST API prefix |
| `API_HOST` / `API_PORT` | No | `0.0.0.0` / `8000` | Uvicorn bind |
| `JWT_SECRET_KEY` | Yes (prod) | placeholder | HMAC secret for JWTs (Phase 2) |
| `JWT_ALGORITHM` | No | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `7` | Refresh token TTL |
| `REMEMBER_ME_EXPIRE_DAYS` | No | `30` | Remember-me refresh TTL |
| `SESSION_TIMEOUT_MINUTES` | No | `60` | Idle session timeout |
| `BCRYPT_ROUNDS` | No | `12` | Password hash cost |
| `CORS_ORIGINS` | No | Streamlit localhost | Comma-separated origins |
| `UPLOAD_DIR` / `REPORTS_DIR` / `LOG_DIR` | No | project folders | Runtime directories |
| `MAX_UPLOAD_SIZE_MB` | No | `10` | Upload size cap |
| `ALLOWED_UPLOAD_EXTENSIONS` | No | pdf,jpg,... | Allowed file suffixes |
| `LOG_LEVEL` / `LOG_JSON` | No | `INFO` / `false` | Logging |
| `SMTP_*` / `TWILIO_*` | No | empty | Notification providers (Phase 6) |
| `STREAMLIT_SERVER_PORT` | No | `8501` | Streamlit port |
| `DEFAULT_THEME` | No | `light` | `light` or `dark` |

Settings are loaded by `backend.config.settings.Settings` via pydantic-settings.
