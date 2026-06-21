"""ORM models: authorized plates (with validity windows) and access events.

Snapshot frames are stored on disk (FrameStore); only their path lives in the DB
(never image BLOBs — see research/PITFALLS.md #8).
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Decision(str, enum.Enum):
    allow = "allow"
    deny = "deny"
    unknown = "unknown"


class AuthorizedPlate(Base):
    __tablename__ = "authorized_plates"

    id: Mapped[int] = mapped_column(primary_key=True)
    # canonical (normalized) plate — matching is always done on this form
    normalized_plate: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    raw_plate: Mapped[str] = mapped_column(String(32))
    # validity window; null bound = open-ended. Stored timezone-aware UTC.
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    def is_valid_at(self, when: datetime) -> bool:
        """True if `when` (tz-aware UTC) falls within the validity window."""
        if self.valid_from is not None and when < _as_utc(self.valid_from):
            return False
        if self.valid_to is not None and when > _as_utc(self.valid_to):
            return False
        return True


class AccessEvent(Base):
    __tablename__ = "access_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    camera_id: Mapped[str] = mapped_column(String(64), index=True)
    raw_plate: Mapped[str] = mapped_column(String(32))
    normalized_plate: Mapped[str] = mapped_column(String(16), index=True)
    decision: Mapped[Decision] = mapped_column(Enum(Decision), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    snapshot_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # set true once shipped to the external log server (Phase 3 INTEG-01).
    # Retention purge must never delete an event with uploaded=false.
    uploaded: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


Index("ix_access_events_plate_camera_ts", AccessEvent.normalized_plate, AccessEvent.camera_id, AccessEvent.ts)


def _as_utc(value: datetime) -> datetime:
    """Coerce a (possibly naive, from SQLite) datetime to tz-aware UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
