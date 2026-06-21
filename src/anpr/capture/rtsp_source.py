"""Robust single-camera RTSP capture.

Decodes an RTSP stream with PyAV in a background thread, exposing only the
*latest* frame (drop-oldest) so downstream recognition never processes stale
backlog. Auto-reconnects with exponential backoff on error/EOF, and a watchdog
forces a reconnect when no new frame arrives within `stall_timeout`.

See research/PITFALLS.md #1 (RTSP death without reconnect).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CameraHealth:
    connected: bool = False
    last_frame_ts: float = 0.0
    reconnect_count: int = 0
    last_error: Optional[str] = None


@dataclass
class RtspSource:
    rtsp_url: str
    camera_id: str = "cam"
    stall_timeout: float = 10.0          # seconds without a frame => reconnect
    backoff_initial: float = 1.0
    backoff_max: float = 30.0
    open_timeout: float = 5.0            # PyAV open/read timeout (microseconds set below)
    # Optional dynamic exposure (INGEST-04). None => Phase 1 behavior (no exposure calls).
    exposure_manager: Any = None
    exposure_sample_every: int = 15      # sample/adjust every N frames, off the hot path

    _frame_count: int = field(default=0, init=False, repr=False)
    _latest: Any = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    _stop: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _thread: Optional[threading.Thread] = field(default=None, init=False, repr=False)
    health: CameraHealth = field(default_factory=CameraHealth, init=False)

    def start(self) -> "RtspSource":
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name=f"rtsp-{self.camera_id}", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def read(self) -> Optional[Any]:
        """Return the latest decoded frame (BGR ndarray) or None if not ready."""
        with self._lock:
            return self._latest

    def is_stalled(self, now: Optional[float] = None) -> bool:
        now = now if now is not None else time.monotonic()
        return self.health.last_frame_ts > 0 and (now - self.health.last_frame_ts) > self.stall_timeout

    # --- internal ---
    def _run(self) -> None:
        import av  # lazy import (PyAV)

        backoff = self.backoff_initial
        while not self._stop.is_set():
            container = None
            try:
                # rtsp over tcp + read timeout (microseconds) for resilience
                container = av.open(
                    self.rtsp_url,
                    options={"rtsp_transport": "tcp", "stimeout": str(int(self.open_timeout * 1_000_000))},
                )
                self.health.connected = True
                self.health.last_error = None
                backoff = self.backoff_initial
                self._decode_loop(container)
            except Exception as exc:  # noqa: BLE001 — any decode error => reconnect
                self.health.connected = False
                self.health.last_error = str(exc)
            finally:
                if container is not None:
                    try:
                        container.close()
                    except Exception:
                        pass
            if self._stop.is_set():
                break
            self.health.reconnect_count += 1
            time.sleep(backoff)
            backoff = min(backoff * 2, self.backoff_max)

    def _decode_loop(self, container: Any) -> None:
        for frame in container.decode(video=0):
            if self._stop.is_set():
                return
            img = frame.to_ndarray(format="bgr24")
            img = self._maybe_adjust_exposure(img)
            with self._lock:
                self._latest = img
            self.health.last_frame_ts = time.monotonic()
            # Watchdog: if the producer stalls mid-stream the outer loop's
            # read timeout (stimeout) raises and triggers reconnect; this guard
            # also breaks if we somehow keep looping without fresh frames.
            if self.is_stalled():
                return

    def _maybe_adjust_exposure(self, img: Any) -> Any:
        """Sample ROI brightness every N frames and correct exposure. No-op when
        no exposure_manager is configured (Phase 1 behavior). Best-effort: any
        error is swallowed so the decode loop never stalls."""
        if self.exposure_manager is None:
            return img
        self._frame_count += 1
        if self._frame_count % max(1, self.exposure_sample_every) != 0:
            return img
        try:
            from .exposure import mean_luminance

            return self.exposure_manager.correct(img, mean_luminance(img))
        except Exception:
            return img
