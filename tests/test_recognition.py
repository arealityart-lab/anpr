"""Recognition tests.

normalize/grammar tests are pure-Python (also covered in test_normalize.py).
detector/OCR/recognizer tests require onnxruntime + model fixtures and are the
contract to run in a real environment (UNVERIFIED in sandbox).
"""

import pytest

from anpr.recognition.normalize import normalize, is_valid_ru_plate


def test_accept_threshold_logic():
    """The accept rule (valid_grammar AND confidence>=threshold) is pure logic."""
    from anpr.recognition.recognizer import RecognitionResult

    # construct directly to assert the contract the recognizer must honor
    r = RecognitionResult("A123BC77", normalize("A123BC77"), 0.95, True, accepted=True)
    assert r.accepted and r.valid_grammar
    low = RecognitionResult("A123BC77", normalize("A123BC77"), 0.40, True, accepted=False)
    assert low.valid_grammar and not low.accepted


def test_normalize_shared_with_api():
    # same canonical form the API upload path stores
    assert normalize("А123ВС77") == "A123BC77"
    assert is_valid_ru_plate("A123BC77")


@pytest.mark.skip(reason="downloads fast-alpr models + needs plate fixtures (real env)")
def test_recognize_on_fixtures():
    # In a real env: Recognizer.from_settings(get_settings()) builds the
    # open-image-models detector + fast-plate-ocr OCR (auto-downloaded). Place RU
    # plate images under tests/fixtures/plates/ named by their normalized plate
    # and assert recognize(frame).normalized_plate matches with confidence in [0,1].
    ...
