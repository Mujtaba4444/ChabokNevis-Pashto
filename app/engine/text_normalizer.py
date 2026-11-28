"""Pashto text normalization (configurable, no Qt).

Two separate ideas:

1. canonical_text()  - one *representation* per text: Unicode NFC, the heh-with-hamza letter ۀ written the way the Windows layout
   types it (ه + U+0654), invisible direction marks removed. This never changes which letters a word contains.
2. normalize_char()  - *equivalence* used for scoring: which different characters count as "the same key press".
   RELAXED merges only real look-alikes (yeh family, kaf, digit styles). STRICT merges nothing.

Pashto-specific letters (ټ ډ ړ ږ ښ ګ ڼ څ ځ ۍ ې ئ ؤ ...) are NEVER merged with their Persian, Arabic or Urdu look-alikes
(گ ڈ ٹ ڑ ں ی ...) in any mode, so a learner cannot hide a wrong letter."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

ZWNJ = "\u200c"
ZWJ = "\u200d"

# invisible direction / formatting marks that a learner cannot see on screen
FORMAT_MARKS = frozenset("\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff\u200b")
# vowel marks (harakat) incl. Pashto zwarakay U+0659. Hamza/madda marks U+0653-0655 are NOT here: they are part of letters.
HARAKAT = frozenset(chr(c) for c in range(0x064B, 0x0653)) | {"\u0656", "\u0657", "\u0658", "\u0659", "\u065a", "\u065b", "\u065c", "\u065d", "\u065e", "\u065f", "\u0670"}

_YEH = {"\u06cc": "\u064a", "\u0649": "\u064a"}     # ی (Farsi yeh), ى (alef maksura) -> ي (Arabic yeh)
_KAF = {"\u0643": "\u06a9"}                          # ك (Arabic kaf) -> ک
_DIGITS: dict[str, str] = {}
for _i in range(10):
    _DIGITS[chr(0x0660 + _i)] = chr(0x06F0 + _i)    # Arabic-Indic -> Extended Arabic-Indic (the style the layout types)
    _DIGITS[str(_i)] = chr(0x06F0 + _i)             # Latin -> Extended Arabic-Indic


@dataclass(frozen=True)
class NormalizationRules:
    unify_yeh: bool = True          # ی ي ى count as the same letter
    unify_kaf: bool = True          # ك ک
    unify_digits: bool = True       # 1 ١ ۱ are the same digit
    strip_diacritics: bool = False  # ignore vowel marks in the target text
    zwnj_as_space: bool = False     # accept a space where ZWNJ is expected
    # representation (not equivalence); keep True unless you need the raw text
    drop_format_marks: bool = True
    nfc: bool = True


RELAXED = NormalizationRules()                                                   # used for ordinary speed/accuracy measurement
STRICT = NormalizationRules(unify_yeh=False, unify_kaf=False, unify_digits=False)  # exact letters: keyboard-layout training


def canonical_text(text: str, rules: NormalizationRules = RELAXED) -> str:
    """The text as it is displayed and typed against. Same letters, one Unicode representation."""
    if rules.drop_format_marks:
        text = "".join(c for c in text if c not in FORMAT_MARKS)
    if rules.nfc:
        text = text.replace("\u06c0", "\u0647\u0654")   # ۀ -> ه + hamza above: the sequence the Windows layout types
        text = unicodedata.normalize("NFC", text)
    if rules.strip_diacritics:
        text = "".join(c for c in text if c not in HARAKAT)
    return text


def normalize_char(ch: str, rules: NormalizationRules = RELAXED) -> str:
    """Equivalence class representative of one character (for comparing a typed and an expected character)."""
    if rules.unify_yeh:
        ch = _YEH.get(ch, ch)
    if rules.unify_kaf:
        ch = _KAF.get(ch, ch)
    if rules.unify_digits:
        ch = _DIGITS.get(ch, ch)
    if rules.zwnj_as_space and ch == ZWNJ:
        ch = " "
    return ch


def normalize(text: str, rules: NormalizationRules = RELAXED) -> str:
    return "".join(normalize_char(c, rules) for c in canonical_text(text, rules))


def chars_match(expected: str, typed: str, rules: NormalizationRules = RELAXED) -> bool:
    return normalize_char(expected, rules) == normalize_char(typed, rules)


def compose_typed(prev: str, ch: str) -> str | None:
    """If typing `ch` right after `prev` forms ONE precomposed letter (ا + ٔ -> أ, و + ٔ -> ؤ, ا + ٓ -> آ ...), return it."""
    composed = unicodedata.normalize("NFC", prev + ch)
    return composed if len(composed) == 1 and composed != prev else None
