"""Lite web console routes (server-rendered, HTMX). UI-01..05.

Manages cameras, controllers, and the API token via the JSON ConfigStore, and
browses event logs + snapshot frames from the DB. Snapshot serving is constrained
to the frame-store root (no path traversal).
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from ..config import get_settings
from ..output.controller import url_allowed
from ..persistence import AccessEvent, FrameStore, session_scope
from ..store import ConfigStore

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "ui" / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

ui_router = APIRouter(tags=["ui"])


def _store() -> ConfigStore:
    return ConfigStore(get_settings().config_store_path)


@ui_router.get("/", response_class=HTMLResponse)
def index() -> RedirectResponse:
    return RedirectResponse(url="/ui/cameras")


@ui_router.get("/ui/cameras", response_class=HTMLResponse)
def cameras_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "cameras.html", {"request": request, "cameras": _store().list_cameras()}
    )


@ui_router.post("/ui/cameras")
def add_camera(
    id: str = Form(...),
    rtsp_url: str = Form(...),
    direction: str = Form(""),
    debounce_seconds: float = Form(5.0),
) -> RedirectResponse:
    _store().upsert_camera(
        {"id": id, "rtsp_url": rtsp_url, "direction": direction or None,
         "debounce_seconds": debounce_seconds, "roi": []}
    )
    return RedirectResponse(url="/ui/cameras", status_code=303)


@ui_router.post("/ui/cameras/{camera_id}/delete")
def delete_camera(camera_id: str) -> RedirectResponse:
    _store().remove_camera(camera_id)
    return RedirectResponse(url="/ui/cameras", status_code=303)


@ui_router.get("/ui/controllers", response_class=HTMLResponse)
def controllers_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "controllers.html", {"request": request, "controllers": _store().list_controllers()}
    )


@ui_router.post("/ui/controllers")
def add_controller(id: str = Form(...), url: str = Form(...)) -> RedirectResponse:
    if not url_allowed(url, get_settings().controller_allowlist):
        raise HTTPException(status_code=400, detail="Controller URL not allowed")
    _store().upsert_controller({"id": id, "url": url})
    return RedirectResponse(url="/ui/controllers", status_code=303)


@ui_router.post("/ui/controllers/{controller_id}/delete")
def delete_controller(controller_id: str) -> RedirectResponse:
    _store().remove_controller(controller_id)
    return RedirectResponse(url="/ui/controllers", status_code=303)


@ui_router.get("/ui/settings", response_class=HTMLResponse)
def settings_page(request: Request) -> HTMLResponse:
    from .auth import effective_token

    return templates.TemplateResponse(
        "settings.html", {"request": request, "token": effective_token()}
    )


@ui_router.post("/ui/settings/rotate-token")
def rotate_token() -> RedirectResponse:
    _store().set_token(secrets.token_urlsafe(32))
    return RedirectResponse(url="/ui/settings", status_code=303)


@ui_router.get("/ui/events", response_class=HTMLResponse)
def events_page(
    request: Request, camera: str = "", decision: str = "", limit: int = 100
) -> HTMLResponse:
    with session_scope() as session:
        stmt = select(AccessEvent).order_by(AccessEvent.ts.desc())
        if camera:
            stmt = stmt.where(AccessEvent.camera_id == camera)
        if decision:
            stmt = stmt.where(AccessEvent.decision == decision)
        events = session.execute(stmt.limit(min(limit, 1000))).scalars().all()
        rows = [
            {"id": e.id, "ts": e.ts, "camera_id": e.camera_id, "plate": e.normalized_plate,
             "decision": e.decision.value, "confidence": e.confidence,
             "has_snapshot": bool(e.snapshot_path)}
            for e in events
        ]
    return templates.TemplateResponse(
        "events.html", {"request": request, "events": rows, "camera": camera, "decision": decision}
    )


@ui_router.get("/ui/snapshot/{event_id}")
def snapshot(event_id: int) -> FileResponse:
    settings = get_settings()
    store = FrameStore(settings.frame_dir)
    with session_scope() as session:
        ev = session.get(AccessEvent, event_id)
        rel = ev.snapshot_path if ev else None
    if not rel:
        raise HTTPException(status_code=404, detail="No snapshot")
    abs_path = os.path.realpath(store.abs_path(rel))
    root = os.path.realpath(settings.frame_dir)
    # path-traversal guard: file must live under the frame-store root
    if os.path.commonpath([abs_path, root]) != root or not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return FileResponse(abs_path, media_type="image/jpeg")
