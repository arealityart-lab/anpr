"""Full single-camera access loop e2e. Requires sqlalchemy + numpy (real env)."""

from datetime import datetime, timezone


def _result(plate_norm, conf=0.95):
    from anpr.recognition.recognizer import RecognitionResult

    return RecognitionResult(
        raw_plate=plate_norm, normalized_plate=plate_norm,
        confidence=conf, valid_grammar=True, accepted=conf >= 0.8,
    )


def test_authorized_plate_opens_and_logs(temp_db):
    import numpy as np
    from sqlalchemy import select

    from anpr.persistence import AccessEvent, AuthorizedPlate, Decision, FrameStore, session_scope
    from anpr.decision.engine import DecisionEngine

    with session_scope() as s:
        s.add(AuthorizedPlate(normalized_plate="A123BC77", raw_plate="А123ВС77"))

    engine = DecisionEngine(frame_store=FrameStore(temp_db["frame_dir"]), controllers=[])
    frame = np.zeros((480, 640, 3), dtype="uint8")
    decision = engine.process(_result("A123BC77"), frame, camera_id="cam1")

    assert decision is Decision.allow
    with session_scope() as s:
        events = s.execute(select(AccessEvent)).scalars().all()
        assert len(events) == 1
        assert events[0].decision is Decision.allow
        assert events[0].snapshot_path is not None


def test_unlisted_plate_is_unknown_no_webhook(temp_db):
    import numpy as np
    from sqlalchemy import select

    from anpr.persistence import AccessEvent, Decision, FrameStore, session_scope
    from anpr.decision.engine import DecisionEngine

    engine = DecisionEngine(frame_store=FrameStore(temp_db["frame_dir"]), controllers=[])
    frame = np.zeros((480, 640, 3), dtype="uint8")
    decision = engine.process(_result("X999XX99"), frame, camera_id="cam1")

    assert decision is Decision.unknown
    with session_scope() as s:
        events = s.execute(select(AccessEvent)).scalars().all()
        assert len(events) == 1 and events[0].decision is Decision.unknown
