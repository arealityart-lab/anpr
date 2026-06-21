"""Request/response schemas for the API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class PlateIn(BaseModel):
    plate: str
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    note: str | None = None


class PlateUploadRequest(BaseModel):
    plates: list[PlateIn]
    # if true, replace the entire authorized list with this payload
    replace: bool = False


class PlateUploadResponse(BaseModel):
    upserted: int
    removed: int


class EventOut(BaseModel):
    id: int
    ts: datetime
    camera_id: str
    raw_plate: str
    normalized_plate: str
    decision: str
    confidence: float
    snapshot_path: str | None
    uploaded: bool
