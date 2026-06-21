"""Write an access event (+ snapshot) for every processed read."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from .frame_store import FrameStore
from .models import AccessEvent, Decision


def log_event(
    session,
    *,
    camera_id: str,
    raw_plate: str,
    normalized_plate: str,
    decision: Decision,
    confidence: float,
    frame: Any = None,
    frame_store: Optional[FrameStore] = None,
    ts: Optional[datetime] = None,
) -> AccessEvent:
    ts = ts or datetime.now(timezone.utc)
    snapshot_path = None
    if frame is not None and frame_store is not None:
        try:
            snapshot_path = frame_store.save(frame, camera_id=camera_id, event_ts=ts)
        except Exception:
            snapshot_path = None  # never fail the decision on a snapshot error
    event = AccessEvent(
        ts=ts,
        camera_id=camera_id,
        raw_plate=raw_plate,
        normalized_plate=normalized_plate,
        decision=decision,
        confidence=confidence,
        snapshot_path=snapshot_path,
        uploaded=False,
    )
    session.add(event)
    session.flush()
    session.refresh(event)
    return event
