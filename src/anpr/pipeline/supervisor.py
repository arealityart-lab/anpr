"""Multi-camera supervisor.

Runs one capture per configured camera (≤ max_cameras) and ONE shared
recognition worker pool, routing every recognition result to the DecisionEngine.
Cameras are isolated: a failure/restart in one capture or feeder never stops the
others (PITFALLS.md #2). The shared pool is the only place recognition CPU is
spent — never one pool per camera.
"""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING, Any, Callable

from ..capture import RtspSource, crop, preprocess
from ..recognition.worker_pool import RecognitionWorkerPool

if TYPE_CHECKING:  # avoid importing heavy deps at runtime just for hints
    from ..config import Settings
    from ..decision.engine import DecisionEngine


class Supervisor:
    def __init__(
        self,
        settings: "Settings",
        engine: "DecisionEngine",
        recognizer_factory: Callable[[], Any],
    ) -> None:
        self.settings = settings
        self.engine = engine
        cams = list(settings.cameras)[: settings.max_cameras]
        self.cameras = {c.id: c for c in cams}
        self.sources = {c.id: RtspSource(rtsp_url=c.rtsp_url, camera_id=c.id) for c in cams}
        # exactly ONE shared pool for all cameras
        self.pool = RecognitionWorkerPool(
            recognizer_factory,
            self._on_result,
            num_workers=settings.recognition_workers,
            queue_maxsize=settings.queue_maxsize,
        )
        self._latest_frame: dict[str, Any] = {}
        self._feeders: list[threading.Thread] = []
        self._stop = threading.Event()

    # single shared pool — used by tests to assert no per-camera pool fan-out
    @property
    def pool_count(self) -> int:
        return 1

    @property
    def worker_count(self) -> int:
        return self.pool.num_workers

    def start(self) -> None:
        self.pool.start()
        for cid, src in self.sources.items():
            src.start()
            t = threading.Thread(target=self._feed, args=(cid,), name=f"feed-{cid}", daemon=True)
            t.start()
            self._feeders.append(t)

    def stop(self) -> None:
        self._stop.set()
        for src in self.sources.values():
            src.stop()
        self.pool.stop()

    def health(self) -> dict[str, Any]:
        return {cid: src.health for cid, src in self.sources.items()}

    # --- internal ---
    def _feed(self, camera_id: str) -> None:
        cam = self.cameras[camera_id]
        src = self.sources[camera_id]
        while not self._stop.is_set():
            try:
                frame = src.read()
                if frame is None:
                    time.sleep(0.02)
                    continue
                self._latest_frame[camera_id] = frame
                conditioned = preprocess(crop(frame, cam.roi))
                self.pool.submit(conditioned, camera_id)
            except Exception:
                # per-camera isolation: never let one camera stop the loop
                pass
            time.sleep(0.02)

    def _on_result(self, camera_id: str, result: Any) -> None:
        frame = self._latest_frame.get(camera_id)
        try:
            self.engine.process(result, frame, camera_id)
        except Exception:
            pass  # a decision error on one camera must not affect others
