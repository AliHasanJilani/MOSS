"""ASGI entrypoint: uvicorn backend.main:app."""

from backend.app import app, create_app

__all__ = ["app", "create_app"]
