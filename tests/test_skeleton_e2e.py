"""Walking-skeleton end-to-end test. Requires numpy/opencv (UNVERIFIED without pip)."""

from datetime import datetime, timezone


def test_skeleton_runs_end_to_end(temp_db):
    import numpy as np
    from sqlalchemy import select

    from anpr.persistence import AccessEvent, AuthorizedPlate, FrameStore, session_scope
    from anpr.pipeline.skeleton import run_skeleton

    # seed the authorized (canonical) plate the placeholder recognizer returns
    with session_scope() as s:
        s.add(AuthorizedPlate(normalized_plate="A123BC77", raw_plate="А123ВС77"))

    frame = np.zeros((480, 640, 3), dtype="uint8")
    store = FrameStore(temp_db["frame_dir"])
    event = run_skeleton(frame, camera_id="cam1", frame_store=store)

    assert event.decision.value == "allow"
    with session_scope() as s:
        rows = s.execute(select(AccessEvent)).scalars().all()
        assert len(rows) == 1
        assert rows[0].snapshot_path is not None
