"""Walking-skeleton pipeline: proves frame -> recognize -> match -> log -> snapshot
-> webhook end to end using placeholders in the recognition / decision / output
seams. Each placeholder is replaced by a real component in a later plan:

    placeholder_recognizer  -> 01-03 recognition core
    skeleton match + webhook -> 01-04 decision engine + controller

Do not extend this module; it exists only to lock the architecture in place.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from ..persistence import AccessEvent, AuthorizedPlate, Decision, FrameStore, session_scope
from ..recognition import normalize
from sqlalchemy import select


@dataclass
class Read:
    raw_plate: str
    normalized_plate: str
    confidence: float


def placeholder_recognizer(frame: Any) -> Read:
    """TODO(01-03): replace with the real ONNX detector + OCR + grammar gate.

    The skeleton returns a fixed read so the rest of the stack can be exercised.
    """
    raw = "А123ВС77"  # Cyrillic input on purpose — exercises normalization
    return Read(raw_plate=raw, normalized_plate=normalize(raw), confidence=0.99)


def run_skeleton(frame: Any, camera_id: str, frame_store: FrameStore) -> AccessEvent:
    """Carry one frame through the full stack. Returns the persisted AccessEvent."""
    now = datetime.now(timezone.utc)
    read = placeholder_recognizer(frame)

    # TODO(01-04): real matcher (validity windows, three-way decision, debounce).
    with session_scope() as session:
        plate = session.execute(
            select(AuthorizedPlate).where(
                AuthorizedPlate.normalized_plate == read.normalized_plate
            )
        ).scalar_one_or_none()
        if plate is not None and plate.is_valid_at(now):
            decision = Decision.allow
        elif plate is not None:
            decision = Decision.deny
        else:
            decision = Decision.unknown

        snapshot_path = None
        try:
            snapshot_path = frame_store.save(frame, camera_id=camera_id, event_ts=now)
        except Exception:
            # In the skeleton, a missing OpenCV must not break the e2e wiring proof.
            snapshot_path = None

        event = AccessEvent(
            ts=now,
            camera_id=camera_id,
            raw_plate=read.raw_plate,
            normalized_plate=read.normalized_plate,
            decision=decision,
            confidence=read.confidence,
            snapshot_path=snapshot_path,
            uploaded=False,
        )
        session.add(event)
        session.flush()
        session.refresh(event)

    if decision is Decision.allow:
        _stub_controller_webhook(read, camera_id)
    return event


def _stub_controller_webhook(read: Read, camera_id: str) -> None:
    """TODO(01-04): replace with the real httpx controller client (timeout+retry,
    off the live path, URL allowlist)."""
    # Skeleton: just record intent; no real network call.
    print(f"[skeleton] would open gate for {read.normalized_plate} on {camera_id}")
