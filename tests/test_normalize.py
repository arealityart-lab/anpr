"""Pure-Python tests for RU plate normalization + grammar gate (no native deps)."""

from anpr.recognition.normalize import normalize, is_valid_ru_plate

# (cyrillic, latin) lookalike pairs that must fold to the same canonical letter
HOMOGLYPHS = [
    ("А", "A"), ("В", "B"), ("Е", "E"), ("К", "K"), ("М", "M"), ("Н", "H"),
    ("О", "O"), ("Р", "P"), ("С", "C"), ("Т", "T"), ("У", "Y"), ("Х", "X"),
]


def test_homoglyph_folding_is_canonical():
    for cyr, lat in HOMOGLYPHS:
        assert normalize(cyr) == lat


def test_mixed_script_plate_folds_to_same_form():
    cyrillic = "А123ВС77"   # all-Cyrillic letters
    latin = "A123BC77"      # Latin lookalikes
    assert normalize(cyrillic) == normalize(latin) == "A123BC77"


def test_separators_and_case_stripped():
    assert normalize(" a 123 bc-77 ") == "A123BC77"


def test_valid_ru_plates_accepted():
    for p in ["A123BC77", "О777ОО777", "Х001ХХ97"]:
        assert is_valid_ru_plate(normalize(p)), p


def test_invalid_plates_rejected():
    for p in ["", "ABC", "1234567", "A12BC77", "Z123BC77"]:
        assert not is_valid_ru_plate(normalize(p)), p
