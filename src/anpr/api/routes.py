"""API routes: upload the authorized-plate list, export event logs."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, select

from ..persistence import AccessEvent, AuthorizedPlate, session_scope
from ..recognition import normalize
from .auth import require_token
from .schemas import EventOut, PlateUploadRequest, PlateUploadResponse

router = APIRouter(prefix="/api", dependencies=[Depends(require_token)])


@router.post("/plates", response_model=PlateUploadResponse)
def upload_plates(payload: PlateUploadRequest) -> PlateUploadResponse:
    """Bulk upsert authorized plates (normalized on write). With replace=true,
    the existing list is cleared first.
    """
    removed = 0
    upserted = 0
    with session_scope() as session:
        if payload.replace:
            removed = session.execute(select(AuthorizedPlate)).scalars().all().__len__()
            session.execute(delete(AuthorizedPlate))
        for item in payload.plates:
            canonical = normalize(item.plate)
            existing = session.execute(
                select(AuthorizedPlate).where(AuthorizedPlate.normalized_plate == canonical)
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    AuthorizedPlate(
                        normalized_plate=canonical,
                        raw_plate=item.plate,
                        valid_from=item.valid_from,
                        valid_to=item.valid_to,
                        note=item.note,
                    )
                )
            else:
                existing.raw_plate = item.plate
                existing.valid_from = item.valid_from
                existing.valid_to = item.valid_to
                existing.note = item.note
            upserted += 1
    return PlateUploadResponse(upserted=upserted, removed=removed)


@router.get("/events", response_model=list[EventOut])
def export_events(
    since: datetime | None = Query(default=None),
    until: datetime | None = Query(default=None),
    limit: int = Query(default=1000, le=10000),
) -> list[EventOut]:
    """Export access events as JSON, optionally filtered by time range."""
    with session_scope() as session:
        stmt = select(AccessEvent).order_by(AccessEvent.ts.desc())
        if since is not None:
            stmt = stmt.where(AccessEvent.ts >= since)
        if until is not None:
            stmt = stmt.where(AccessEvent.ts <= until)
        stmt = stmt.limit(limit)
        events = session.execute(stmt).scalars().all()
        return [
            EventOut(
                id=e.id,
                ts=e.ts,
                camera_id=e.camera_id,
                raw_plate=e.raw_plate,
                normalized_plate=e.normalized_plate,
                decision=e.decision.value,
                confidence=e.confidence,
                snapshot_path=e.snapshot_path,
                uploaded=e.uploaded,
            )
            for e in events
        ]
