"""Best-practice frame preprocessing before recognition.

Conditions a (already ROI-cropped) frame for the detector/OCR: optional
grayscale + CLAHE to improve contrast under uneven lighting, then resize to the
recognizer's expected input. Kept deliberately light for CPU budgets.
"""

from __future__ import annotations

from typing import Any, Optional


def preprocess(
    frame: Any,
    *,
    target_size: Optional[tuple[int, int]] = None,
    equalize: bool = True,
):
    """Return a conditioned copy of `frame` (BGR ndarray).

    - equalize: apply CLAHE on the luminance channel to fight glare/low light.
    - target_size: (w, h) to resize to the recognizer's expected input.
    """
    import cv2  # lazy

    out = frame
    if equalize:
        lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        out = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    if target_size is not None:
        out = cv2.resize(out, target_size, interpolation=cv2.INTER_AREA)
    return out
