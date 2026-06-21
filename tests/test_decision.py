"""Decision-layer tests.

`decide` and the API/DB paths need sqlalchemy; `Debouncer` and `url_allowed`
are pure. In the sandbox only Debouncer is import-isolatable (no native deps);
the rest are the contract to run where deps install.
"""

from datetime import datetime, timedelta, timezone


# --- matcher (requires sqlalchemy via AuthorizedPlate) ---
def test_decide_allow_deny_unknown():
    from anpr.persistence import AuthorizedPlate, Decision
    from anpr.decision.matcher import decide

    now = datetime(2026, 6, 21, 12, 0, tzinfo=timezone.utc)
    listed = AuthorizedPlate(
        normalized_plate="A123BC77", raw_plate="A123BC77",
        valid_from=now - timedelta(days=1), valid_to=now + timedelta(days=1),
    )
    # authorized, in-window, confident -> allow
    assert decide(listed, now, 0.95, 0.80) is Decision.allow
    # authorized but low confidence -> deny (never allow on low confidence)
    assert decide(listed, now, 0.50, 0.80) is Decision.deny
    # authorized but expired -> deny
    expired = AuthorizedPlate(
        normalized_plate="A123BC77", raw_plate="A123BC77",
        valid_from=now - timedelta(days=5), valid_to=now - timedelta(days=1),
    )
    assert decide(expired, now, 0.95, 0.80) is Decision.deny
    # not listed -> unknown
    assert decide(None, now, 0.95, 0.80) is Decision.unknown


# --- debounce (pure) ---
def test_debounce_suppresses_duplicates():
    from anpr.decision.debounce import Debouncer

    d = Debouncer()
    assert d.should_emit("A123BC77", "cam1", now=100.0, window_seconds=5.0) is True
    # same plate/camera within window -> suppressed
    assert d.should_emit("A123BC77", "cam1", now=102.0, window_seconds=5.0) is False
    # outside window -> emits again
    assert d.should_emit("A123BC77", "cam1", now=106.0, window_seconds=5.0) is True
    # different camera -> not suppressed
    assert d.should_emit("A123BC77", "cam2", now=102.0, window_seconds=5.0) is True


# --- controller URL allowlist (pure logic) ---
def test_url_allowlist():
    from anpr.output.controller import url_allowed

    assert url_allowed("http://gate.local/open", []) is True
    assert url_allowed("ftp://gate.local/open", []) is False
    assert url_allowed("http://evil.example/open", ["gate.local"]) is False
    assert url_allowed("http://gate.local/open", ["gate.local"]) is True
