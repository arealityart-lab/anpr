"""Russian license-plate normalization and grammar validation.

This is the single canonical normalizer used by BOTH the API plate-upload path
and the recognizer, so the stored authorized list and live reads compare in the
same form. Russian plates legally use only 12 letters that have Latin lookalikes:

    А В Е К М Н О Р С Т У Х   (Cyrillic)
    A B E K M H O P C T Y X   (Latin lookalikes)

OCR models emit a mix of scripts, so we fold every confusable glyph to a single
canonical (Latin) representation before matching. See research/PITFALLS.md #6.

NOTE: The GOST plate grammar encoded here (private-vehicle format
`L DDD LL RR[R]`) should be confirmed against an authoritative GOST source and
extended for other series in a real environment (recorded in the SUMMARY).
"""

from __future__ import annotations

import re

# Cyrillic -> Latin lookalike folding (canonical form is Latin).
_FOLD = {
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H",
    "О": "O", "Р": "P", "С": "C", "Т": "T", "У": "Y", "Х": "X",
}
# The 12 canonical letters allowed in Russian plates.
_ALLOWED_LETTERS = set("ABEKMHOPCTYX")

_SEP_RE = re.compile(r"[\s\-_.]+")

# Private vehicle plate: letter, 3 digits, 2 letters, 2-3 digit region.
# e.g. А123ВС77 -> A123BC77
_RU_PRIVATE_RE = re.compile(
    r"^[ABEKMHOPCTYX]\d{3}[ABEKMHOPCTYX]{2}\d{2,3}$"
)


def normalize(text: str) -> str:
    """Return the canonical plate form: uppercased, separators stripped,
    Cyrillic lookalikes folded to Latin. Non-plate characters are dropped.
    """
    if text is None:
        return ""
    text = _SEP_RE.sub("", text).upper()
    out = []
    for ch in text:
        folded = _FOLD.get(ch, ch)
        out.append(folded)
    return "".join(out)


def is_valid_ru_plate(canonical: str) -> bool:
    """True if `canonical` (already normalized) matches a known Russian plate
    grammar. Acts as a cheap, high-precision filter/prior before/after OCR.
    """
    if not canonical:
        return False
    # Every letter must be one of the 12 allowed (digits handled by the regex).
    if any(c.isalpha() and c not in _ALLOWED_LETTERS for c in canonical):
        return False
    return bool(_RU_PRIVATE_RE.match(canonical))
