"""Data-layer tests. Requires sqlalchemy (UNVERIFIED in sandbox without pip)."""

from datetime import datetime, timedelta, timezone


def test_authorized_plate_roundtrip(temp_db):
    from sqlalchemy import select
    from anpr.persistence import AuthorizedPlate, session_scope

    with session_scope() as s:
        s.add(AuthorizedPlate(normalized_plate="A123BC77", raw_plate="А123ВС77"))

    with session_scope() as s:
        got = s.execute(
            select(AuthorizedPlate).where(AuthorizedPlate.normalized_plate == "A123BC77")
        ).scalar_one()
        assert got.raw_plate == "А123ВС77"


def test_validity_window():
    from anpr.persistence import AuthorizedPlate

    now = datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc)
    p = AuthorizedPlate(
        normalized_plate="A123BC77",
        raw_plate="A123BC77",
        valid_from=now - timedelta(days=1),
        valid_to=now + timedelta(days=1),
    )
    assert p.is_valid_at(now)
    assert not p.is_valid_at(now + timedelta(days=2))
    assert not p.is_valid_at(now - timedelta(days=2))


def test_no_blob_column():
    """Frames must live on disk — assert the schema has no LargeBinary column."""
    from sqlalchemy import LargeBinary
    from anpr.persistence import AccessEvent

    for col in AccessEvent.__table__.columns:
        assert not isinstance(col.type, LargeBinary)
