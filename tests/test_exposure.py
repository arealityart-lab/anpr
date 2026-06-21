"""Exposure tests.

The control law + manager arithmetic are pure (no native deps) and run in the
sandbox. Frame metrics/tonemap and capture integration need numpy/opencv/av and
are the contract to run in a real environment.
"""

from anpr.capture.exposure import ExposureController, ExposureManager


def test_control_law_steps_down_when_overexposed():
    c = ExposureController(target_brightness=110, hysteresis=15, max_step=0.1)
    # sustained over-exposed input -> exposure decreases monotonically, each step <= max_step
    e = 0.8
    prev = e
    for _ in range(5):
        e = c.next_exposure(brightness=220, current_exposure=e)
        assert e <= prev and (prev - e) <= 0.1 + 1e-9
        prev = e
    assert e < 0.8  # converged downward


def test_control_law_dead_band_no_oscillation():
    c = ExposureController(target_brightness=110, hysteresis=15, max_step=0.1)
    # within the dead-band (|b-target| <= hysteresis) nothing changes
    assert c.next_exposure(brightness=120, current_exposure=0.5) == 0.5
    assert c.next_exposure(brightness=100, current_exposure=0.5) == 0.5


def test_control_law_increases_when_dark():
    c = ExposureController(target_brightness=110, hysteresis=15, max_step=0.1)
    assert c.next_exposure(brightness=40, current_exposure=0.5) == 0.6


def test_manager_software_fallback_when_no_onvif():
    mgr = ExposureManager(ExposureController(110, 15, 0.1), onvif_setter=None)
    assert mgr.uses_software_fallback is True


def test_manager_swallows_onvif_error():
    def boom(_):
        raise RuntimeError("camera offline")

    mgr = ExposureManager(ExposureController(110, 15, 0.1), onvif_setter=boom, initial_exposure=0.8)
    # adjust must not raise even though the ONVIF setter throws
    e = mgr.adjust(brightness=220)
    assert e < 0.8 and mgr.uses_software_fallback is False
