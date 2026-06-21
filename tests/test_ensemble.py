"""Ensemble combination tests — combine() is pure (no native deps)."""

from anpr.recognition.recognizer import RecognitionResult
from anpr.recognition.ensemble import combine


def _r(plate, conf):
    # raw == normalized for these tests (already canonical)
    return RecognitionResult(plate, plate, conf, valid_grammar=True, accepted=conf >= 0.8)


def test_confidence_weighted_voting_recovers_correct_plate():
    # each member misses a DIFFERENT character; weighted vote should recover A123BC77
    members = [
        _r("A123BC77", 0.90),  # correct
        _r("A123BX77", 0.88),  # wrong at pos 5 (C->X)
        _r("A123BC79", 0.87),  # wrong at pos 7 (7->9)
    ]
    out = combine(members, "confidence_weighted_voting", accept_threshold=0.80)
    assert out.normalized_plate == "A123BC77"
    assert out.accepted is True  # valid grammar + confident


def test_highest_confidence_picks_top_member():
    out = combine([_r("A123BC77", 0.70), _r("X999XX99", 0.95)], "highest_confidence")
    assert out.normalized_plate == "X999XX99"


def test_unanimous_requires_agreement():
    agree = combine([_r("A123BC77", 0.9), _r("A123BC77", 0.8)], "unanimous", accept_threshold=0.8)
    assert agree.normalized_plate == "A123BC77" and agree.accepted is True
    disagree = combine([_r("A123BC77", 0.9), _r("A123BX77", 0.9)], "unanimous", accept_threshold=0.8)
    assert disagree.accepted is False  # disagreement -> never accept


def test_majority_picks_modal_plate():
    out = combine([_r("A123BC77", 0.6), _r("A123BC77", 0.6), _r("X999XX99", 0.99)], "majority")
    assert out.normalized_plate == "A123BC77"


def test_single_member_is_parity():
    out = combine([_r("A123BC77", 0.91)], "confidence_weighted_voting")
    assert out.normalized_plate == "A123BC77" and out.accepted is True


def test_invalid_consensus_not_accepted():
    out = combine([_r("A12", 0.99), _r("A12", 0.99)], "majority")  # invalid grammar
    assert out.valid_grammar is False and out.accepted is False
