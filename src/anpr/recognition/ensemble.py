"""Configurable multi-model ensemble (RECOG-02/03).

`combine()` merges N per-model RecognitionResults into one using a selectable
strategy, then applies the canonical RU normalization + grammar gate to the
consensus (the gate dominates accuracy for constrained plates). `combine()` is
pure — it operates only on RecognitionResults, so it is unit-tested without
onnxruntime. `EnsembleRecognizer` runs the member recognizers and delegates to
`combine()`; a single member behaves identically to the Phase 1 recognizer.
"""

from __future__ import annotations

from collections import Counter
from statistics import mean
from typing import Any, Iterable, Optional

from .normalize import is_valid_ru_plate, normalize
from .recognizer import RecognitionResult

# Strategy tokens (match config.CombinationStrategy values). Compared as strings
# so this module stays importable without the pydantic config (and a str-enum
# compares equal to its value).
_HIGHEST = "highest_confidence"
_UNANIMOUS = "unanimous"
_MAJORITY = "majority"
_WEIGHTED = "confidence_weighted_voting"


def _finalize(raw: str, plate: str, confidence: float, accept_threshold: float, *, accepted: Optional[bool] = None) -> RecognitionResult:
    canonical = normalize(plate)
    valid = is_valid_ru_plate(canonical)
    if accepted is None:
        accepted = valid and confidence >= accept_threshold
    return RecognitionResult(
        raw_plate=raw,
        normalized_plate=canonical,
        confidence=confidence,
        valid_grammar=valid,
        accepted=accepted,
    )


def combine(
    results: Iterable[RecognitionResult],
    strategy: Any,
    accept_threshold: float = 0.80,
) -> Optional[RecognitionResult]:
    """Merge per-model results into one consensus RecognitionResult."""
    strategy = str(getattr(strategy, "value", strategy))
    items = [r for r in results if r is not None and r.normalized_plate]
    if not items:
        return None
    if len(items) == 1 or strategy == _HIGHEST:
        best = max(items, key=lambda r: r.confidence)
        return _finalize(best.raw_plate, best.normalized_plate, best.confidence, accept_threshold)

    if strategy == _UNANIMOUS:
        plates = {r.normalized_plate for r in items}
        if len(plates) == 1:
            conf = mean(r.confidence for r in items)
            return _finalize(items[0].raw_plate, items[0].normalized_plate, conf, accept_threshold)
        # disagreement -> never accept (high-precision gate)
        best = max(items, key=lambda r: r.confidence)
        return _finalize(best.raw_plate, best.normalized_plate, min(r.confidence for r in items),
                         accept_threshold, accepted=False)

    if strategy == _MAJORITY:
        counts = Counter(r.normalized_plate for r in items)
        winner, _ = counts.most_common(1)[0]
        agree = [r for r in items if r.normalized_plate == winner]
        return _finalize(agree[0].raw_plate, winner, mean(r.confidence for r in agree), accept_threshold)

    # confidence_weighted_voting (default): per-position vote weighted by model
    # confidence, over the most common candidate length. Recovers the correct
    # plate when each model misses a different character.
    length, _ = Counter(len(r.normalized_plate) for r in items).most_common(1)[0]
    cands = [r for r in items if len(r.normalized_plate) == length]
    chars: list[str] = []
    for i in range(length):
        weights: dict[str, float] = {}
        for r in cands:
            ch = r.normalized_plate[i]
            weights[ch] = weights.get(ch, 0.0) + r.confidence
        chars.append(max(weights, key=weights.get))
    plate = "".join(chars)
    conf = mean(r.confidence for r in cands)
    return _finalize(plate, plate, conf, accept_threshold)


class EnsembleRecognizer:
    def __init__(self, members: list[Any], strategy: CombinationStrategy, accept_threshold: float = 0.80) -> None:
        if not members:
            raise ValueError("EnsembleRecognizer needs at least one member")
        self.members = members
        self.strategy = strategy
        self.accept_threshold = accept_threshold

    def recognize(self, frame: Any) -> Optional[RecognitionResult]:
        results = [m.recognize(frame) for m in self.members]
        return combine(results, self.strategy, self.accept_threshold)
