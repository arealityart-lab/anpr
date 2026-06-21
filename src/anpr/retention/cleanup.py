"""Time-based retention purge (EVENT-03).

Correctness invariant (research/PITFALLS.md #9): an event is NEVER deleted until
it has been uploaded to the external server. `is_purgeable` is pure and unit-
tested; `purge_expired` deletes the qualifying rows AND their snapshot files.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional


def is_purgeable(uploaded: bool, ts: datetime, cutoff: datetime) -> bool:
    """An event can be purged iff it has been uploaded AND is older than cutoff."""
    ts_utc = ts if ts.tzinfo is not None else ts.replace(tzinfo=timezone.utc)
    return bool(uploaded) and ts_utc < cutoff


def purge_expired(session, frame_store, retention_days: int, now: Optional[datetime] = None) -> dict:
    """Delete uploaded events older than `retention_days` and remove their
    snapshot files. Returns {"purged": n, "retained_unuploaded": m} where m counts
    expired-but-un-uploaded events that were intentionally kept (a warning signal).
    """
    import os

    from sqlalchemy import select

    from ..persistence import AccessEvent

    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=retention_days)

    purged = 0
    retained_unuploaded = 0
    events = session.execute(select(AccessEvent).where(AccessEvent.ts < cutoff)).scalars().all()
    for ev in events:
        if not ev.uploaded:
            retained_unuploaded += 1
            continue
        if ev.snapshot_path:
            try:
                os.remove(frame_store.abs_path(ev.snapshot_path))
            except OSError:
                pass  # file already gone; proceed to delete the row
        session.delete(ev)
        purged += 1
    return {"purged": purged, "retained_unuploaded": retained_unuploaded}
