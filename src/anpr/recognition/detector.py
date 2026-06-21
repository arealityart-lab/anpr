"""ONNX plate detector (CPU).

Loads a plate-detection ONNX model via onnxruntime with intra-op threads pinned
to 1 (parallelism comes from the worker-pool count in Phase 2, not BLAS threads —
see ARCHITECTURE.md). Returns candidate plate bounding boxes for a frame.

The model artifact is provided at runtime via Settings.detector_model_path; this
module owns inference + post-processing, not the weights.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class PlateBox:
    x1: int
    y1: int
    x2: int
    y2: int
    score: float


def _make_session(model_path: str, intra_op_threads: int):
    import onnxruntime as ort  # lazy

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = intra_op_threads
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(model_path, sess_options=opts, providers=["CPUExecutionProvider"])


class PlateDetector:
    def __init__(self, model_path: str, *, intra_op_threads: int = 1) -> None:
        if not model_path:
            raise ValueError("detector_model_path is not configured")
        self.session = _make_session(model_path, intra_op_threads)
        self._input_name = self.session.get_inputs()[0].name

    def detect(self, frame: Any, *, conf_threshold: float = 0.3) -> list[PlateBox]:
        """Run detection on a BGR frame; return plate boxes above conf_threshold."""
        import numpy as np  # lazy

        blob = self._preprocess(frame)
        outputs = self.session.run(None, {self._input_name: blob})
        return self._postprocess(outputs, frame.shape, conf_threshold, np)

    # --- model-specific glue (adapt to the chosen detector's I/O in real env) ---
    def _preprocess(self, frame: Any):
        import cv2  # lazy
        import numpy as np

        img = cv2.resize(frame, (640, 640))
        img = img[:, :, ::-1].astype("float32") / 255.0  # BGR->RGB, normalize
        img = np.transpose(img, (2, 0, 1))[None, ...]  # NCHW
        return img

    def _postprocess(self, outputs, frame_shape, conf_threshold: float, np) -> list[PlateBox]:
        """Decode raw detector outputs into PlateBox list.

        Detector output layout varies by model; this implements the common
        [N, 6] = (x1,y1,x2,y2,score,cls) convention scaled to the input size.
        Adapt to the chosen model's actual output in a real environment.
        """
        h, w = frame_shape[:2]
        boxes: list[PlateBox] = []
        dets = np.array(outputs[0]).reshape(-1, 6) if outputs else np.empty((0, 6))
        sx, sy = w / 640.0, h / 640.0
        for x1, y1, x2, y2, score, _cls in dets:
            if score < conf_threshold:
                continue
            boxes.append(
                PlateBox(int(x1 * sx), int(y1 * sy), int(x2 * sx), int(y2 * sy), float(score))
            )
        # largest/highest-score box first
        boxes.sort(key=lambda b: b.score, reverse=True)
        return boxes
