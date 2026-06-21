"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from ..config import get_settings
from ..persistence import init_engine
from .routes import router


def create_app(*, create_all: bool = True) -> FastAPI:
    settings = get_settings()
    init_engine(settings.database_url, create_all=create_all)

    app = FastAPI(title="ANPR Server", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(router)
    return app
