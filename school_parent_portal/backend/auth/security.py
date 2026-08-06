"""Opaque token hashing helpers (refresh / reset / verify)."""

from __future__ import annotations

import hashlib
import secrets


def generate_token(nbytes: int = 32) -> str:
    """Return a URL-safe random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Store only SHA-256 hashes of opaque tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
