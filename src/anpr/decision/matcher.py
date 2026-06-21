"""Access decision: allow / deny / unknown.

Matching is on the canonical (normalized) plate. Validity windows are evaluated
in UTC (research/PITFALLS.md #5). A listed plate read below the accept threshold
is denied, never allowed (#3 false-accept). `decide` is pure logic and unit-
tested; `match` adds the DB lookup.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..persistence import AuthorizedPlate, Decision


def decide(
    plate: Optional[AuthorizedPlate],
    now: datetime,
    confidence: float,
    accept_threshold: float,
) -> Decision:
    """Resolve a decision from a (possibly None) authorized plate + read confidence."""
    if plate is None:
        return Decision.unknown
    if confidence < accept_threshold:
        # listed, but we are not confident this is really that plate -> do not open
        return Decision.deny
    if not plate.is_valid_at(now):
        return Decision.deny
    return Decision.allow


def match(session, normalized_plate: str, now: datetime, confidence: float, accept_threshold: float) -> Decision:
    plate = session.execute(
        select(AuthorizedPlate).where(AuthorizedPlate.normalized_plate == normalized_plate)
    ).scalar_one_or_none()
    return decide(plate, now, confidence, accept_threshold)
