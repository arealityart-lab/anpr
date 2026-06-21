"""Bearer-token authentication dependency.

The token is compared in constant time and is never logged.
"""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from ..config import get_settings


def require_token(authorization: str | None = Header(default=None)) -> None:
    """FastAPI dependency: reject any request without a valid Bearer token."""
    settings = get_settings()
    expected = f"Bearer {settings.api_token}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        # 401 with WWW-Authenticate; do NOT echo the provided token.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API token",
            headers={"WWW-Authenticate": "Bearer"},
        )
