"""Real single-camera pipeline: capture -> ROI -> preprocess -> recognize ->
decide. This supersedes pipeline/skeleton.py (which only proved the wiring).
Multi-camera concurrency (process-per-camera + shared worker pool) is Phase 2.
"""

from __future__ import annotations

import time

from ..capture import RtspSource, crop, preprocess
from ..config import CameraConfig, Settings
from ..decision.engine import DecisionEngine
from ..persistence import FrameStore
from ..recognition.recognizer import Recognizer


class CameraPipeline:
    def __init__(
        self,
        camera: CameraConfig,
        recognizer: Recognizer,
        engine: DecisionEngine,
    ) -> None:
        self.camera = camera
        self.recognizer = recognizer
        self.engine = engine
        self.source = RtspSource(rtsp_url=camera.rtsp_url, camera_id=camera.id)

    def start(self) -> None:
        self.source.start()

    def stop(self) -> None:
        self.source.stop()

    def step(self) -> None:
        """Process the latest frame, if any. Intended to be called in a loop."""
        frame = self.source.read()
        if frame is None:
            return
        region = crop(frame, self.camera.roi)
        conditioned = preprocess(region)
        result = self.recognizer.recognize(conditioned)
        if result is None:
            return
        # snapshot the full frame (not the crop) for operator review
        self.engine.process(result, frame, self.camera.id)

    def run_forever(self, poll_interval: float = 0.05) -> None:  # pragma: no cover
        self.start()
        try:
            while True:
                self.step()
                time.sleep(poll_interval)
        finally:
            self.stop()


def build_pipeline(camera: CameraConfig, settings: Settings, engine: DecisionEngine) -> CameraPipeline:
    recognizer = Recognizer.from_settings(settings)
    return CameraPipeline(camera, recognizer, engine)
