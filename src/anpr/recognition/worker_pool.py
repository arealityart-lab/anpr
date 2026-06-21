"""Shared CPU recognition worker pool.

One pool serves ALL cameras (not one pool per camera — ARCHITECTURE.md). Input
is a bounded, drop-oldest buffer so a burst of frames never blocks producers or
builds an unbounded backlog: real-time decisions beat stale frames. Workers each
build the configured recognizer ONCE and call recognize() on submitted items.

onnxruntime releases the GIL during inference, so a thread pool genuinely
parallelizes ONNX recognition; the worker model is injected via
`recognizer_factory` so it can be swapped for processes if a chosen model holds
the GIL.
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Any, Callable, Optional


class _BoundedDropOldest:
    """A thread-safe bounded buffer that drops the OLDEST item on overflow."""

    def __init__(self, maxsize: int) -> None:
        self.maxsize = max(1, maxsize)
        self._dq: deque = deque()
        self._cond = threading.Condition()
        self._closed = False
        self.dropped = 0

    def put(self, item: Any) -> bool:
        """Append item; if full, drop the oldest first. Never blocks. Returns
        True if an older item was dropped."""
        with self._cond:
            dropped = False
            if len(self._dq) >= self.maxsize:
                self._dq.popleft()
                self.dropped += 1
                dropped = True
            self._dq.append(item)
            self._cond.notify()
            return dropped

    def get(self) -> Optional[Any]:
        with self._cond:
            while not self._dq and not self._closed:
                self._cond.wait()
            if self._dq:
                return self._dq.popleft()
            return None  # closed and empty

    def depth(self) -> int:
        with self._cond:
            return len(self._dq)

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()


class RecognitionWorkerPool:
    def __init__(
        self,
        recognizer_factory: Callable[[], Any],
        on_result: Callable[[str, Any], None],
        *,
        num_workers: int,
        queue_maxsize: int = 2,
    ) -> None:
        self._factory = recognizer_factory
        self._on_result = on_result
        self.num_workers = max(1, num_workers)
        self._buf = _BoundedDropOldest(queue_maxsize)
        self._threads: list[threading.Thread] = []

    def submit(self, frame: Any, camera_id: str) -> bool:
        """Enqueue a frame for recognition. Never blocks; drop-oldest on overflow."""
        return self._buf.put((camera_id, frame))

    @property
    def queue_depth(self) -> int:
        return self._buf.depth()

    @property
    def dropped(self) -> int:
        return self._buf.dropped

    def start(self) -> "RecognitionWorkerPool":
        for i in range(self.num_workers):
            t = threading.Thread(target=self._run, name=f"recog-{i}", daemon=True)
            t.start()
            self._threads.append(t)
        return self

    def stop(self) -> None:
        self._buf.close()
        for t in self._threads:
            t.join(timeout=2.0)

    def _run(self) -> None:
        recognizer = self._factory()  # built once per worker, not per frame
        while True:
            item = self._buf.get()
            if item is None:
                return  # closed
            camera_id, frame = item
            try:
                result = recognizer.recognize(frame)
            except Exception:
                continue  # a bad frame must not kill the worker
            if result is not None:
                self._on_result(camera_id, result)
