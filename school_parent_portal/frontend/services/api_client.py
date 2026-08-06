"""HTTP client for the FastAPI backend."""

from __future__ import annotations

from typing import Any, Optional

import httpx

from backend.config import get_settings


class ApiError(Exception):
    def __init__(self, message: str, *, status_code: int = 400, payload: Any = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload


class ApiClient:
    """Thin httpx wrapper used by Streamlit pages."""

    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None):
        settings = get_settings()
        host = "127.0.0.1" if settings.api_host in {"0.0.0.0", "::"} else settings.api_host
        self.base_url = (base_url or f"http://{host}:{settings.api_port}").rstrip("/")
        self.token = token
        self.timeout = 30.0

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: Optional[dict] = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(
                    method,
                    url,
                    json=json,
                    params=params,
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            raise ApiError(f"API unreachable: {exc}", status_code=503) from exc

        if response.status_code >= 400:
            detail = "Request failed"
            try:
                body = response.json()
                detail = body.get("detail", detail)
                if isinstance(detail, dict):
                    detail = detail.get("message") or str(detail)
            except Exception:
                detail = response.text or detail
            raise ApiError(str(detail), status_code=response.status_code, payload=response.text)
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    def login(self, email: str, password: str, remember_me: bool = False) -> dict:
        return self.request(
            "POST",
            "/api/v1/auth/login",
            json={"email": email, "password": password, "remember_me": remember_me},
        )

    def me(self) -> dict:
        return self.request("GET", "/api/v1/auth/me")

    def logout(self, refresh_token: Optional[str] = None) -> dict:
        return self.request(
            "POST",
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )

    def refresh(self, refresh_token: str) -> dict:
        return self.request(
            "POST",
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

    def health(self) -> dict:
        return self.request("GET", "/health")
