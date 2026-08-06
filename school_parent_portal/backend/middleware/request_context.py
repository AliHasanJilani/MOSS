"""Request middleware helpers for auth context."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from backend.utils.logging import get_logger

logger = get_logger("middleware.auth")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a request id and log auth-protected failures lightly."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request.state.request_id = request.headers.get("x-request-id") or "-"
        response = await call_next(request)
        response.headers["X-Request-Id"] = str(request.state.request_id)
        return response
