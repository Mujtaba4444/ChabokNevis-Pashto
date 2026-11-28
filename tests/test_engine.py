"""Stage 4: Pashto text normalization and the typing engine."""
import pathlib
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.engine.statistics_engine import accuracy, wpm  # noqa: E402
from app.engine.text_normalizer import (RELAXED, STRICT, NormalizationRules, ZWNJ, canonical_text, chars_match,  # noqa: E402
                                        compose_typed, normalize, normalize_char)
from app.engine.typing_engine import CharState, TypingEngine  # noqa: E402

HAMZA = "\u0654"


# ---- canonical representation -------------------------------------------------------------------
def test_nfc_composes_hamza_and_madda_letters():
    assert canonical_text("ا" + HAMZA) == "أ" and canonical_text("و" + HAMZA) == "ؤ"
    assert canonical_text("ي" + HAMZA) == "ئ" and canonical_text("ا\u0653") == "آ"
    assert canonical_text("پښتو") == "پښتو"                         # Pashto letters have no decomposition: untouched


def test_heh_with_hamza_is_written_the_way_the_windows_layout_types_it():
    assert canonical_text("\u06c0") == "\u0647" + HAMZA              # ۀ -> ه + ٔ
    assert unicodedata.normalize("NFC", "\u0647" + HAMZA) == "\u0647" + HAMZA     # NFC would not undo it


def test_invisible_direction_marks_are_dropped_but_zwnj_is_kept():
    assert canonical_text("ا\u200eب\u200f") == "اب" and canonical_text("ا" + ZWNJ + "ب") == "ا" + ZWNJ + "ب"


def test_strip_diacritics_removes_vowel_marks_but_keeps_letter_marks():
    rules = NormalizationRules(strip_diacritics=True)
    assert canonical_text("پَښتُو", rules) == "پښتو" and canonical_text("ٙ", rules) == ""      # zwarakay is a vowel mark
    assert canonical_text("ه" + HAMZA, rules) == "ه" + HAMZA and canonical_text("أ", rules) == "أ"


# ---- which characters count as the same key press ------------------------------------------------
def test_relaxed_merges_only_real_lookalikes():
    assert chars_match("ي", "ی") and chars_match("ي", "ى") and chars_match("ک", "ك")
    assert chars_match("۳", "٣") and chars_match("۳", "3") and chars_match("۰", "0")


def test_strict_merges_nothing():
    for a, b in (("ي", "ی"), ("ک", "ك"), ("۳", "3"), ("۳", "٣")):
        assert not chars_match(a, b, STRICT)


def test_pashto_specific_letters_are_never_confused_with_look_alikes_in_any_mode():
    pairs = [("ګ", "گ"), ("ډ", "ڈ"), ("ټ", "ٹ"), ("ړ", "ڑ"), ("ں", "ن"), ("ڼ", "ن"), ("ې", "ی"), ("ې", "ي"), ("ۍ", "ی"),
             ("ۍ", "ې"), ("ئ", "ي"), ("ښ", "ش"), ("ږ", "ژ"), ("ځ", "ح"), ("څ", "چ"), ("ه", "ة"), ("ا", "آ"), ("ا", "أ"), ("ؤ", "و")]
    for a, b in pairs:
        for rules in (RELAXED, STRICT):
            assert not chars_match(a, b, rules), (a, b)


def test_zwnj_as_space_is_optional():
    assert not chars_match(ZWNJ, " ") and chars_match(ZWNJ, " ", NormalizationRules(zwnj_as_space=True))
    assert normalize("ا" + ZWNJ + "ب", NormalizationRules(zwnj_as_space=True)) == "ا ب"


def test_normalize_char_examples():
    assert normalize_char("ك") == "ک" and normalize_char("ی") == "ي" and normalize_char("ګ") == "ګ"


def test_compose_typed_only_for_real_composition():
    assert compose_typed("ا", HAMZA) == "أ" and compose_typed("و", HAMZA) == "ؤ"
    assert compose_typed("ب", "ا") is None and compose_typed("ب", HAMZA) is None


# ---- engine -----------------------------------------------------------------------------------------
def test_engine_flow_and_accuracy():
    e = TypingEngine("سلام")
    assert e.type_char("س") and e.type_char("ل") and e.type_char("ا")
    assert e.type_char("x") is False
    assert e.finished and e.correct_chars == 3 and e.remaining == 0 and e.uncorrected_errors == 1
    r = e.result(60)
    assert r["total_characters"] == 4 and r["accuracy"] == 75.0 and r["uncorrected_errors"] == 1
    assert e.type_char("م") is None


def test_backspace_and_states():
    e = TypingEngine("اب")
    e.type_char("x"); e.backspace()
    assert e.states() == [CharState.CURRENT, CharState.PENDING] and e.remaining == 2
    e.type_char("ا"); e.type_char("ب")
    assert e.finished and e.correct_chars == 2 and e.incorrect_keystrokes == 1


def test_types_a_pashto_word_with_all_its_special_letters():
    word = "ټډړږښګڼڅځۍېئؤ"
    e = TypingEngine(word)
    assert all(e.type_char(c) for c in word) and e.finished and e.result(30)["accuracy"] == 100.0


def test_relaxed_accepts_farsi_yeh_for_arabic_yeh_but_strict_does_not():
    assert TypingEngine("ي").type_char("ی") is True
    assert TypingEngine("ي", STRICT).type_char("ی") is False and TypingEngine("ي", STRICT).type_char("ي") is True


def test_target_is_stored_canonically_and_extended_canonically():
    e = TypingEngine("ا" + HAMZA + "\u200e")
    assert e.target == "أ"
    e.extend(" ه\u06c0")
    assert e.target == "أ ه" + "\u0647" + HAMZA


def test_precomposed_target_can_be_typed_in_one_key_or_as_base_plus_mark():
    one = TypingEngine("أب")
    assert one.type_char("أ") is True and one.position == 1
    two = TypingEngine("أب")
    assert two.type_char("ا") is False and two.position == 1 and two.uncorrected_errors == 1
    assert two.type_char(HAMZA) is True and two.position == 1 and two.uncorrected_errors == 0      # composition: same position
    assert two.states() == [CharState.CORRECT, CharState.CURRENT]
    assert two.type_char("ب") is True and two.finished
    r = two.result(60)
    assert r["correct_characters"] == 3 and r["incorrect_characters"] == 0 and r["total_characters"] == 3


def test_backspace_undoes_a_composition_before_removing_the_letter():
    e = TypingEngine("أب")
    e.type_char("ا"); e.type_char(HAMZA)
    assert e.backspace() is True and e.position == 1 and e.uncorrected_errors == 1       # back to the wrong base letter
    assert e.backspace() is True and e.position == 0
    assert e.backspace() is False


def test_heh_with_hamza_is_two_keystrokes():
    e = TypingEngine("\u06c0")                            # authored as ۀ, typed as ه then ٔ
    assert e.target == "\u0647" + HAMZA
    assert e.type_char("ه") is True and e.type_char(HAMZA) is True and e.finished


def test_a_mark_that_does_not_complete_the_letter_is_just_a_wrong_key():
    e = TypingEngine("بب")
    assert e.type_char("ا") is False and e.type_char(HAMZA) is False and e.position == 2


def test_mixed_pashto_english_and_numbers():
    text = "Windows ۱۰ پښتو"
    e = TypingEngine(text)
    typed = "Windows 10 پښتو"                            # Latin digits are accepted for Persian-style digits (relaxed)
    assert all(e.type_char(c) for c in typed) and e.finished
    s = TypingEngine("۱۰", STRICT)
    assert s.type_char("1") is False


def test_raw_and_net_speed_are_distinct():
    e = TypingEngine("abcde")
    for ch in "abXde":
        e.type_char(ch)
    r = e.result(60)
    assert r["raw_wpm"] == 1.0 and abs(r["wpm"] - 0.8) < 1e-9     # 5 keystrokes vs 4 correct characters, 1 minute


def test_stats_formulas():
    assert wpm(50, 60) == 10.0 and accuracy(9, 10) == 90.0 and wpm(5, 0) == 0


# ---- Stage 7: stop on error ------------------------------------------------------------------------------
def test_stop_on_error_wrong_key_counts_but_does_not_advance():
    e = TypingEngine("اب", stop_on_error=True)
    assert e.type_char("x") is False and e.position == 0 and e.blocked and e.remaining == 2
    assert e.type_char("ا") is True and e.position == 1 and not e.blocked
    assert e.type_char("ب") is True and e.finished
    r = e.result(60)
    assert r["incorrect_characters"] == 1 and r["correct_characters"] == 2 and r["total_characters"] == 3 and r["uncorrected_errors"] == 0
    assert abs(r["accuracy"] - 200 / 3) < 1e-9


def test_stop_on_error_backspace_drops_the_held_wrong_key_then_removes_letters_normally():
    e = TypingEngine("اب", stop_on_error=True)
    e.type_char("ا"); e.type_char("x")
    assert e.blocked and e.backspace() is True and not e.blocked and e.position == 1
    assert e.backspace() is True and e.position == 0 and e.backspace() is False


def test_stop_on_error_still_accepts_a_base_letter_plus_mark_for_a_precomposed_target():
    e = TypingEngine("أب", stop_on_error=True)
    assert e.type_char("ا") is False and e.blocked and e.position == 0
    assert e.type_char(HAMZA) is True and e.position == 1 and not e.blocked                  # ا + ٔ = أ
    r = e.result(60)
    assert r["correct_characters"] == 2 and r["incorrect_characters"] == 0 and r["total_characters"] == 2


def test_normal_mode_is_unchanged_by_the_new_option():
    e = TypingEngine("اب")
    assert e.type_char("x") is False and e.position == 1 and not e.blocked and e.uncorrected_errors == 1
