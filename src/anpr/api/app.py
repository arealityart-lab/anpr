"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from ..config import get_settings
from ..persistence import FrameStore, init_engine, session_scope
from ..retention.cleanup import purge_expired
from ..output.log_uploader import make_http_post_fn, upload_pending
from ..scheduler import PeriodicScheduler
from .routes import router
from .ui_routes import ui_router


def _build_scheduler() -> PeriodicScheduler:
    """Register the upload job BEFORE the retention job so uploads run first
    (upload-before-purge invariant)."""
    sched = PeriodicScheduler()
    settings = get_settings()

    def _upload_job() -> None:
        s = get_settings()
        if not s.log_upload_url:
            return
        with session_scope() as session:
            upload_pending(session, make_http_post_fn(s.log_upload_url), s.log_upload_batch_size)

    def _retention_job() -> None:
        s = get_settings()
        with session_scope() as session:
            purge_expired(session, FrameStore(s.frame_dir), s.retention_days)

    sched.register("log-upload", _upload_job, settings.log_upload_interval_seconds)
    sched.register("retention", _retention_job, settings.retention_check_interval_seconds)
    return sched


def create_app(*, create_all: bool = True, run_scheduler: bool = True) -> FastAPI:
    settings = get_settings()
    init_engine(settings.database_url, create_all=create_all)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        sched = _build_scheduler().start() if run_scheduler else None
        try:
            yield
        finally:
            if sched is not None:
                sched.stop()

    app = FastAPI(title="ANPR Server", version="0.1.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(router)

    # Lite web console (UI-01..06) + its static assets.
    static_dir = Path(__file__).resolve().parent.parent / "ui" / "static"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    app.include_router(ui_router)
    return app
