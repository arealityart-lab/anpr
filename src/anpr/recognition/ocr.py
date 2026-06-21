"""ONNX plate OCR recognizer (CPU).

Reads a cropped plate image and returns the decoded string plus an aggregate
confidence. Threads pinned to 1 (see detector.py rationale). The model artifact
is provided via Settings.ocr_model_path.

If the chosen OCR model exposes per-character confidence, `recognize` returns it
so the ensemble in Phase 2 can do confidence-weighted voting; otherwise it
returns a single aggregate score and the ensemble falls back to
highest_confidence / unanimous (ARCHITECTURE.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OcrResult:
    text: str
    confidence: float
    char_confidences: list[float] = field(default_factory=list)


class PlateOcr:
    def __init__(self, model_path: str, *, intra_op_threads: int = 1) -> None:
        if not model_path:
            raise ValueError("ocr_model_path is not configured")
        import onnxruntime as ort  # lazy

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = intra_op_threads
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            model_path, sess_options=opts, providers=["CPUExecutionProvider"]
        )
        self._input_name = self.session.get_inputs()[0].name

    def recognize(self, plate_crop: Any) -> OcrResult:
        import numpy as np  # lazy

        blob = self._preprocess(plate_crop)
        logits = self.session.run(None, {self._input_name: blob})[0]
        return self._decode(np.array(logits), np)

    def _preprocess(self, crop: Any):
        import cv2  # lazy
        import numpy as np

        img = cv2.resize(crop, (128, 32))  # typical plate-OCR input
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype("float32") / 255.0
        return img[None, None, ...]  # N,C,H,W

    def _decode(self, logits: Any, np) -> OcrResult:
        """CTC-style greedy decode: argmax per timestep, collapse repeats/blanks.

        `_ALPHABET[0]` is the CTC blank. Adapt the alphabet + blank index to the
        chosen model in a real environment.
        """
        probs = _softmax(logits, np)  # [T, C]
        idx = probs.argmax(axis=-1)
        conf_per_t = probs.max(axis=-1)
        chars: list[str] = []
        char_confs: list[float] = []
        prev = -1
        for t, c in enumerate(idx):
            if c != prev and c != 0:  # skip blanks + repeats
                chars.append(_ALPHABET[c] if c < len(_ALPHABET) else "")
                char_confs.append(float(conf_per_t[t]))
            prev = c
        text = "".join(chars)
        agg = float(np.mean(char_confs)) if char_confs else 0.0
        return OcrResult(text=text, confidence=agg, char_confidences=char_confs)


# blank + digits + the 12 Russian plate letters (Latin canonical form)
_ALPHABET = ["", *"0123456789", *"ABEKMHOPCTYX"]


def _softmax(x: Any, np):
    x = x.reshape(-1, x.shape[-1])
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)
