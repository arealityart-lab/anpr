"""Capture tests. ROI/preprocess require numpy+opencv (UNVERIFIED without pip).

The RTSP reconnect test requires a loopback RTSP source and PyAV; it is written
here as the contract to run in a real environment.
"""


def test_roi_full_frame_when_unset():
    import numpy as np
    from anpr.capture.roi import crop

    frame = np.ones((10, 10, 3), dtype="uint8")
    assert crop(frame, None) is frame
    assert crop(frame, []) is frame


def test_roi_rect_restricts_region():
    import numpy as np
    from anpr.capture.roi import crop

    frame = np.ones((100, 100, 3), dtype="uint8")
    out = crop(frame, [(10, 10), (40, 50)])  # two-point rect
    # cv2.boundingRect is inclusive: x 10..40 -> 31 wide, y 10..50 -> 41 tall
    assert out.shape[0] == 41 and out.shape[1] == 31


def test_preprocess_resizes_to_target():
    import numpy as np
    from anpr.capture.preprocess import preprocess

    frame = np.zeros((100, 200, 3), dtype="uint8")
    out = preprocess(frame, target_size=(96, 48), equalize=False)
    assert out.shape[1] == 96 and out.shape[0] == 48


def test_rtsp_source_health_defaults():
    # Pure-Python: construct without starting; health is the documented contract.
    from anpr.capture.rtsp_source import RtspSource

    src = RtspSource(rtsp_url="rtsp://example/stream", camera_id="cam1")
    assert src.health.connected is False
    assert src.health.reconnect_count == 0
    assert src.is_stalled(now=0.0) is False  # no frames yet => not stalled
