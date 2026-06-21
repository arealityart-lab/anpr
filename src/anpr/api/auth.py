"""Bearer-token authentication dependency.

The token is compared in constant time and is never logged.
"""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from ..config import get_settings


def effective_token() -> str:
    """The active API token: a rotated token from the config store if set,
    otherwise the env/Settings token (so Phase 1 behavior holds with no store)."""
    settings = get_settings()
    from ..store import ConfigStore

    return ConfigStore(settings.config_store_path).get_token() or settings.api_token


def require_token(authorization: str | None = Header(default=None)) -> None:
    """FastAPI dependency: reject any request without a valid Bearer token."""
    expected = f"Bearer {effective_token()}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        # 401 with WWW-Authenticate; do NOT echo the provided token.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API token",
            headers={"WWW-Authenticate": "Bearer"},
        )
