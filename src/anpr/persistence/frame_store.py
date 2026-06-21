"""On-disk snapshot frame storage. The DB holds only the returned relative path."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any


class FrameStore:
    def __init__(self, root: str) -> None:
        self.root = root
        os.makedirs(self.root, exist_ok=True)

    def save(self, frame: Any, *, camera_id: str, event_ts: datetime | None = None) -> str:
        """Encode `frame` (a BGR numpy array) to JPEG on disk; return a path
        relative to the store root, suitable for AccessEvent.snapshot_path.
        """
        ts = (event_ts or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S_%f")
        # date-sharded directory keeps any single dir from growing unbounded
        day = (event_ts or datetime.now(timezone.utc)).strftime("%Y%m%d")
        rel_dir = os.path.join(camera_id, day)
        abs_dir = os.path.join(self.root, rel_dir)
        os.makedirs(abs_dir, exist_ok=True)
        rel_path = os.path.join(rel_dir, f"{ts}.jpg")
        abs_path = os.path.join(self.root, rel_path)

        # Lazy import so the data layer imports even where OpenCV is absent.
        import cv2  # type: ignore

        ok = cv2.imwrite(abs_path, frame)
        if not ok:
            raise IOError(f"Failed to write snapshot to {abs_path}")
        return rel_path

    def abs_path(self, rel_path: str) -> str:
        return os.path.join(self.root, rel_path)
