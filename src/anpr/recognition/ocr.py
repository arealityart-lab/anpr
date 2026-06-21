"""Plate OCR via fast-plate-ocr (CCT ONNX, CPU).

Wraps `fast_plate_ocr.LicensePlateRecognizer` behind our OcrResult interface.
The v2 "global" models are trained on the Global License Plate Dataset, which
includes Russian plates; Russian plates use only Latin-lookalike letters, so the
model emits Latin output that our normalize() already treats as canonical.

Model is selected by hub name (e.g. "cct-xs-v2-global-model") or a local ONNX
path. Per-character confidences (when returned) feed the Phase 2 ensemble's
confidence-weighted voting. Decision: see PROJECT.md Key Decisions / STACK.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DEFAULT_OCR_MODEL = "cct-xs-v2-global-model"


@dataclass
class OcrResult:
    text: str
    confidence: float
    char_confidences: list[float] = field(default_factory=list)


class PlateOcr:
    def __init__(self, model: str = DEFAULT_OCR_MODEL, *, intra_op_threads: int = 1) -> None:
        from fast_plate_ocr import LicensePlateRecognizer  # lazy

        self._impl = LicensePlateRecognizer(model)

    def recognize(self, plate_crop: Any) -> OcrResult:
        # return_confidence=True -> (plates, per-char-confidence array)
        res = self._impl.run(plate_crop, return_confidence=True)
        return self._parse(res)

    @staticmethod
    def _parse(res: Any) -> OcrResult:
        import numpy as np

        if isinstance(res, tuple) and len(res) == 2:
            plates, probs = res
            text = plates[0] if isinstance(plates, (list, tuple)) and plates else str(plates)
            arr = np.asarray(probs, dtype="float32")
            row = arr[0] if arr.ndim > 1 else arr
            char_confs = [float(x) for x in row.ravel().tolist()]
            confidence = float(np.mean(char_confs)) if char_confs else 0.0
            return OcrResult(text=str(text), confidence=confidence, char_confidences=char_confs)
        # confidence not returned
        text = res[0] if isinstance(res, (list, tuple)) and res else str(res)
        return OcrResult(text=str(text), confidence=0.0)
