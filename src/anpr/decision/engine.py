"""Decision engine: turn a recognition result into a logged, debounced, gated
access decision and (on allow) a controller webhook.

Logging always happens; the controller webhook fires only when the decision is
`allow` AND the read is not a debounced duplicate. The webhook is fired off the
live path (background thread) so a slow controller never stalls recognition.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Iterable, Optional

from ..persistence import Decision, FrameStore, session_scope
from ..persistence.event_log import log_event
from ..recognition.recognizer import RecognitionResult
from .debounce import Debouncer
from .matcher import match
from ..output.controller import Controller


class DecisionEngine:
    def __init__(
        self,
        *,
        frame_store: FrameStore,
        controllers: Iterable[Controller] = (),
        accept_threshold: float = 0.80,
        debounce_window_seconds: float = 5.0,
        debouncer: Optional[Debouncer] = None,
    ) -> None:
        self.frame_store = frame_store
        self.controllers = list(controllers)
        self.accept_threshold = accept_threshold
        self.debounce_window_seconds = debounce_window_seconds
        self.debouncer = debouncer or Debouncer()

    def process(
        self,
        result: RecognitionResult,
        frame: Any,
        camera_id: str,
        *,
        now_utc: Optional[datetime] = None,
        now_mono: Optional[float] = None,
    ) -> Decision:
        now_utc = now_utc or datetime.now(timezone.utc)
        now_mono = now_mono if now_mono is not None else time.monotonic()

        with session_scope() as session:
            decision = match(
                session, result.normalized_plate, now_utc, result.confidence, self.accept_threshold
            )
            log_event(
                session,
                camera_id=camera_id,
                raw_plate=result.raw_plate,
                normalized_plate=result.normalized_plate,
                decision=decision,
                confidence=result.confidence,
                frame=frame,
                frame_store=self.frame_store,
                ts=now_utc,
            )

        # Controller fan-out: only on allow, and only once per debounce window.
        if decision is Decision.allow and self.controllers:
            if self.debouncer.should_emit(
                result.normalized_plate, camera_id, now_mono, self.debounce_window_seconds
            ):
                for controller in self.controllers:
                    controller.fire_async(
                        plate=result.normalized_plate, camera=camera_id, decision=decision.value
                    )
        return decision
