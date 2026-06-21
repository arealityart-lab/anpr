"""Per-camera region-of-interest cropping.

ROI is applied BEFORE preprocessing/recognition to cut CPU and avoid reading
adjacent lanes / parked cars (research/PITFALLS.md, ARCHITECTURE.md). A polygon
ROI is reduced to its bounding box for the crop; pixels outside the polygon are
masked to black so detection only sees the zone. Empty ROI => full frame.
"""

from __future__ import annotations

from typing import Any, Sequence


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
