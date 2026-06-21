"""Per-camera region-of-interest cropping.

ROI is applied BEFORE preprocessing/recognition to cut CPU and avoid reading
adjacent lanes / parked cars (research/PITFALLS.md, ARCHITECTURE.md). A polygon
ROI is reduced to its bounding box for the crop; pixels outside the polygon are
masked to black so detection only sees the zone. Empty ROI => full frame.
"""

from __future__ import annotations

from typing import Any, Sequence


def validate_polygon(points: Any, *, max_w: int | None = None, max_h: int | None = None) -> bool:
    """True if `points` is a valid ROI polygon: >=3 vertices, each an (x, y) pair
    of non-negative ints within the frame bounds (when provided). Used by the UI
    ROI-save endpoint; the saved shape is exactly what crop() consumes."""
    if not isinstance(points, (list, tuple)) or len(points) < 3:
        return False
    for p in points:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            return False
        x, y = p
        if not isinstance(x, int) or not isinstance(y, int) or x < 0 or y < 0:
            return False
        if max_w is not None and x > max_w:
            return False
        if max_h is not None and y > max_h:
            return False
    return True


def crop(frame: Any, roi: Sequence[tuple[int, int]] | None):
    """Return the ROI region of `frame`. If `roi` is empty/None, return the
    frame unchanged. `frame` is a BGR ndarray; `roi` is a list of (x, y) points.
    """
    if not roi:
        return frame

    import numpy as np  # lazy
    import cv2  # lazy

    pts = np.array(roi, dtype=np.int32)
    x, y, w, h = cv2.boundingRect(pts)
    h_img, w_img = frame.shape[:2]
    # clamp to image bounds
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w_img, x + w), min(h_img, y + h)

    region = frame[y0:y1, x0:x1]
    if len(pts) <= 2:
        # a rectangle was given as two points or a degenerate poly — bbox is enough
        return region

    # mask out everything outside the polygon within the bbox
    mask = np.zeros(region.shape[:2], dtype=np.uint8)
    shifted = pts - [x0, y0]
    cv2.fillPoly(mask, [shifted], 255)
    return cv2.bitwise_and(region, region, mask=mask)
