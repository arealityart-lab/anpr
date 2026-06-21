"""Retention + upload + scheduler tests.

`is_purgeable` and `PeriodicScheduler` are pure (run in the sandbox). `purge_expired`
and `upload_pending` need sqlalchemy and run in a real env.
"""

import threading
import time
from datetime import datetime, timedelta, timezone


# --- pure: purge predicate ---
def test_is_purgeable_requires_uploaded_and_expired():
    from anpr.retention.cleanup import is_purgeable

    now = datetime(2026, 6, 21, tzinfo=timezone.utc)
    cutoff = now - timedelta(days=30)
    old = now - timedelta(days=40)
    recent = now - timedelta(days=1)

    assert is_purgeable(True, old, cutoff) is True          # uploaded + expired
    assert is_purgeable(False, old, cutoff) is False         # expired but NOT uploaded -> keep
    assert is_purgeable(True, recent, cutoff) is False       # uploaded but not expired


# --- pure: scheduler ---
def test_scheduler_runs_then_stops():
    from anpr.scheduler import PeriodicScheduler

    n = {"c": 0}
    s = PeriodicScheduler()
    s.register("tick", lambda: n.__setitem__("c", n["c"] + 1), interval_seconds=0.02)
    s.start()
    time.sleep(0.15)
    s.stop()
    ran = n["c"]
    assert ran >= 1
    time.sleep(0.05)
    assert n["c"] == ran  # no more runs after stop


def test_scheduler_survives_job_exception():
    from anpr.scheduler import PeriodicScheduler

    good = {"c": 0}

    def boom():
        raise RuntimeError("job failed")

    s = PeriodicScheduler()
    s.register("boom", boom, interval_seconds=0.02)
    s.register("good", lambda: good.__setitem__("c", good["c"] + 1), interval_seconds=0.02)
    s.start()
    time.sleep(0.15)
    s.stop()
    assert good["c"] >= 1  # the good job kept running despite the failing one


# --- real env (needs sqlalchemy) ---
def test_purge_keeps_unuploaded(temp_db):
    from anpr.persistence import AccessEvent, Decision, FrameStore, session_scope
    from anpr.retention.cleanup import purge_expired

    old = datetime.now(timezone.utc) - timedelta(days=40)
    with session_scope() as s:
        s.add(AccessEvent(ts=old, camera_id="c", raw_plate="A123BC77", normalized_plate="A123BC77",
                          decision=Decision.allow, confidence=0.9, uploaded=True))
        s.add(AccessEvent(ts=old, camera_id="c", raw_plate="X999XX99", normalized_plate="X999XX99",
                          decision=Decision.unknown, confidence=0.9, uploaded=False))

    with session_scope() as s:
        res = purge_expired(s, FrameStore(temp_db["frame_dir"]), retention_days=30)
    assert res["purged"] == 1 and res["retained_unuploaded"] == 1


def test_upload_marks_and_resumes(temp_db):
    from anpr.persistence import AccessEvent, Decision, session_scope
    from anpr.output.log_uploader import upload_pending

    with session_scope() as s:
        for i in range(3):
            s.add(AccessEvent(camera_id="c", raw_plate="A123BC77", normalized_plate="A123BC77",
                              decision=Decision.allow, confidence=0.9, uploaded=False))

    sent = []
    with session_scope() as s:
        res = upload_pending(s, lambda payloads: (sent.extend(payloads) or True), batch_size=2)
    assert res["uploaded"] == 3 and len(sent) == 3

    # failing post leaves them unsent (resumable) — none re-sent here since all uploaded
    with session_scope() as s:
        res2 = upload_pending(s, lambda payloads: False, batch_size=2)
    assert res2["uploaded"] == 0  # nothing pending
