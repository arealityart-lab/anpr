"""Idempotent, resumable external log upload (INTEG-01).

Selects events not yet uploaded (in id order), posts them with the event id as an
idempotency key, and marks them uploaded only on success. On failure it stops
cleanly so the next run resumes — never marking unsent events, never duplicating
(research/PITFALLS.md #10). `post_fn` is injected so the core is testable without
a network; `make_http_post_fn` provides the default httpx sender.
"""

from __future__ import annotations

from typing import Any, Callable


def event_payload(ev: Any) -> dict:
    """Serialize an AccessEvent for upload; `id` is the idempotency key."""
    return {
        "id": ev.id,
        "ts": ev.ts.isoformat(),
        "camera_id": ev.camera_id,
        "raw_plate": ev.raw_plate,
        "normalized_plate": ev.normalized_plate,
        "decision": ev.decision.value if hasattr(ev.decision, "value") else str(ev.decision),
        "confidence": ev.confidence,
    }


def upload_pending(session, post_fn: Callable[[list[dict]], bool], batch_size: int = 200) -> dict:
    """Upload not-yet-uploaded events in id order. Returns counts; stops at the
    first batch that fails to send (resumable next run)."""
    from sqlalchemy import select

    from ..persistence import AccessEvent

    uploaded = 0
    while True:
        events = (
            session.execute(
                select(AccessEvent)
                .where(AccessEvent.uploaded.is_(False))
                .order_by(AccessEvent.id.asc())
                .limit(batch_size)
            )
            .scalars()
            .all()
        )
        if not events:
            break
        payloads = [event_payload(e) for e in events]
        if not post_fn(payloads):
            return {"uploaded": uploaded, "stopped_early": True}  # resume next run
        for e in events:
            e.uploaded = True
        session.flush()
        uploaded += len(events)
        if len(events) < batch_size:
            break
    return {"uploaded": uploaded, "stopped_early": False}


def make_http_post_fn(url: str, *, timeout: float = 5.0, max_retries: int = 2) -> Callable[[list[dict]], bool]:
    """Default sender: POST a batch to `url` with bounded retries. Returns True
    on success. The batch carries event ids so the receiver can dedupe."""

    def _post(payloads: list[dict]) -> bool:
        import httpx  # lazy

        for i in range(max_retries + 1):
            try:
                resp = httpx.post(url, json={"events": payloads}, timeout=timeout)
                if resp.status_code < 400:
                    return True
                if resp.status_code < 500:
                    return False  # client error: don't hammer
            except Exception:
                if i == max_retries:
                    return False
        return False

    return _post
