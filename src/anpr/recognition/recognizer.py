"""Recognition pipeline: detect -> OCR -> normalize -> grammar gate -> confidence.

This is the real recognizer that replaces the 01-01 placeholder. A single model
path runs here; the configurable multi-model ensemble is Phase 2 (RECOG-02/03),
which will combine multiple RecognitionResults via a voting policy. The
normalization + grammar gate already dominates accuracy for constrained RU
plates and runs even with one model.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .detector import PlateDetector
from .normalize import is_valid_ru_plate, normalize
from .ocr import PlateOcr


@dataclass
class RecognitionResult:
    raw_plate: str           # OCR text before normalization
    normalized_plate: str    # canonical form used for matching
    confidence: float        # aggregate OCR confidence in [0, 1]
    valid_grammar: bool      # passes the RU plate grammar gate
    accepted: bool           # confidence >= accept_threshold AND valid_grammar


class Recognizer:
    def __init__(
        self,
        detector: PlateDetector,
        ocr: PlateOcr,
        *,
        accept_threshold: float = 0.80,
    ) -> None:
        self.detector = detector
        self.ocr = ocr
        self.accept_threshold = accept_threshold

    @classmethod
    def from_settings(cls, settings) -> "Recognizer":
        det = PlateDetector(
            settings.detector_model_path, intra_op_threads=settings.onnx_intra_op_threads
        )
        ocr = PlateOcr(
            settings.ocr_model_path, intra_op_threads=settings.onnx_intra_op_threads
        )
        return cls(det, ocr, accept_threshold=settings.accept_threshold)

    def recognize(self, frame: Any) -> Optional[RecognitionResult]:
        """Recognize the best plate in `frame`, or None if no plate detected."""
        boxes = self.detector.detect(frame)
        if not boxes:
            return None
        b = boxes[0]
        crop = frame[max(0, b.y1):b.y2, max(0, b.x1):b.x2]
        ocr = self.ocr.recognize(crop)

        canonical = normalize(ocr.text)
        valid = is_valid_ru_plate(canonical)
        accepted = valid and ocr.confidence >= self.accept_threshold
        return RecognitionResult(
            raw_plate=ocr.text,
            normalized_plate=canonical,
            confidence=ocr.confidence,
            valid_grammar=valid,
            accepted=accepted,
        )
