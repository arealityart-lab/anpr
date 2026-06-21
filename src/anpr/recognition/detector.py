"""Plate detection via open-image-models (YOLOv9 ONNX, CPU).

Wraps `open_image_models.LicensePlateDetector` behind our PlateBox interface so
the recognizer/ensemble stay decoupled from the detector library. Model is
selected by hub name (e.g. "yolo-v9-t-384-license-plate-end2end"); a local ONNX
path can be passed instead. Decision: see PROJECT.md Key Decisions / STACK.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

DEFAULT_DETECTOR_MODEL = "yolo-v9-t-384-license-plate-end2end"


@dataclass
class PlateBox:
    x1: int
    y1: int
    x2: int
    y2: int
    score: float


class PlateDetector:
    def __init__(self, model: str = DEFAULT_DETECTOR_MODEL, *, intra_op_threads: int = 1) -> None:
        # intra_op_threads is advisory: pin ORT threads via OMP_NUM_THREADS / the
        # onnxruntime session env at process start (Phase 2 worker pinning).
        from open_image_models import LicensePlateDetector  # lazy

        self._impl = LicensePlateDetector(detection_model=model)

    def detect(self, frame: Any, *, conf_threshold: float = 0.3) -> list[PlateBox]:
        detections = self._impl.predict(frame)
        boxes: list[PlateBox] = []
        for d in detections:
            bb = getattr(d, "bounding_box", d)
            score = float(getattr(d, "confidence", getattr(d, "score", 1.0)))
            if score < conf_threshold:
                continue
            boxes.append(
                PlateBox(
                    int(getattr(bb, "x1")),
                    int(getattr(bb, "y1")),
                    int(getattr(bb, "x2")),
                    int(getattr(bb, "y2")),
                    score,
                )
            )
        boxes.sort(key=lambda b: b.score, reverse=True)
        return boxes
