"""Stage 5: the Pashto curriculum, practice texts and the content linter."""

import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()

from app.core.content_lint import PASHTO_SPECIFIC, lint_lessons, lint_pool  # noqa: E402
from app.core.layouts import load_layouts  # noqa: E402
from app.services.content_service import ALPHABET, ContentService  # noqa: E402

LAYOUT = load_layouts()["pashto_afghanistan"]
LESSONS = json.loads((ROOT / "content/pashto/lessons.json").read_text(encoding="utf-8"))
POOL = json.loads((ROOT / "content/pashto/pool.json").read_text(encoding="utf-8"))
LOCALES = {
    p.stem: json.loads(p.read_text(encoding="utf-8"))
    for p in (ROOT / "app/i18n/locales").glob("*.json")
}


class _S:
    def get(self, k):
        return None


SVC = ContentService(_S())


def _lesson(**kw):
    d = {
        "id": "L1-01",
        "level": 1,
        "title": "t",
        "intro": "i",
        "status": "draft",
        "drill": "بت",
        "length": 50,
        "new": "بت",
    }
    d.update(kw)
    return d


def _errors(lessons, locales=None):
    return lint_lessons(lessons, LAYOUT, locales).errors


# ---- the shipped content ------------------------------------------------------------------------
def test_shipped_content_passes_the_linter_without_errors():
    assert _errors(LESSONS, LOCALES) == [] and lint_pool(POOL, LAYOUT).errors == []


def test_four_levels_with_a_gradual_curriculum():
    levels = {lv: [d for d in LESSONS if d["level"] == lv] for lv in (1, 2, 3, 4)}
    assert [len(levels[lv]) for lv in (1, 2, 3, 4)] == [14, 8, 6, 9]
    assert len({d["id"] for d in LESSONS}) == 37
    assert all(
        d["status"] == "draft" for d in LESSONS
    )  # nothing is claimed as reviewed
    # difficulty grows by kind of content: single-key drills -> words -> phrases/sentences -> paragraphs and challenges
    assert (
        sum("text" in d for d in levels[1]) == 1 and levels[1][-1]["id"] == "L1-14"
    )  # beginner = drills, then simple words
    assert all(
        d["text"].count(".") >= 2 for d in levels[3] if "text" in d
    )  # intermediate texts are multi-sentence
    assert min(len(d["text"]) for d in levels[3] if "text" in d) >= 90
    assert any(d.get("strict") for d in levels[3]) and any(
        d.get("target_wpm") for d in levels[3]
    )  # intermediate challenges
    # advanced level (4) should have both strict and speed challenges
    assert any(d.get("strict") for d in levels[4]) and any(
        d.get("target_wpm") for d in levels[4]
    )
    assert any(
        d.get("pass_accuracy") for d in levels[4] if d.get("pass_accuracy", 0) >= 95
    )


def test_beginner_teaches_home_row_first_then_rows_then_shift_letters_then_words():
    intro = "".join(d.get("new", "") for d in LESSONS if d["level"] == 1)
    assert intro.startswith("بتلاسنمشکګ")  # home row before anything else
    assert set(intro) >= set(
        PASHTO_SPECIFIC
    )  # every Pashto-specific letter is taught in level 1
    words = next(d for d in LESSONS if d["id"] == "L1-14")
    assert "text" in words and set(words["text"]) - {" "} <= set(
        intro
    )  # simple words use only letters already taught


def test_every_pashto_specific_letter_is_practised_in_the_lessons():
    used = "".join(d.get("text", "") + d.get("drill", "") for d in LESSONS)
    assert all(c in used for c in PASHTO_SPECIFIC)


def test_lessons_load_with_their_requirements():
    by_id = {l.id: l for l in SVC.lessons()}
    assert (
        len(by_id) == 37
        and by_id["L3-05"].strict
        and by_id["L3-05"].pass_accuracy == 95
    )
    assert (
        by_id["L3-06"].target_wpm == 20
        and by_id["L3-06"].pass_accuracy == 90
        and by_id["L1-01"].pass_accuracy == 80
    )
    assert (
        all(l.status == "draft" for l in by_id.values())
        and by_id["L1-01"].key == "pashto/L1-01"
    )


def test_drill_lessons_generate_only_their_own_letters():
    for lesson in SVC.lessons():
        if lesson.drill:
            text = SVC.lesson_text(lesson)
            assert len(text) >= lesson.length - 5 and set(text) - {" "} <= set(
                lesson.drill
            )
        else:
            assert SVC.lesson_text(lesson) == lesson.text


def test_practice_texts_come_from_the_pool_and_empty_categories_stay_empty():
    for cat in ("words", "sentences", "paragraphs", "conversation", "educational"):
        text = SVC.practice_text(cat, 2, 120)
        assert len(text) >= 120 and all(
            w in " ".join(POOL[cat]) for w in text.split(" ")
        )
    text = SVC.practice_text("literature", 2, 100)
    assert len(text) >= 100 and all(
        w in " ".join(POOL["literature"]) for w in text.split(" ")
    )
    chars = SVC.practice_text("characters", 1, 100)
    assert set(chars) - {" "} <= set(ALPHABET)


def test_practice_alphabet_is_fully_typeable_and_has_every_special_letter():
    assert all(LAYOUT.locate(c) for c in ALPHABET) and all(
        c in ALPHABET for c in PASHTO_SPECIFIC
    )


# ---- the linter really catches mistakes -------------------------------------------------------------------
def test_linter_accepts_a_minimal_valid_lesson():
    assert _errors(
        [
            _lesson(),
            _lesson(id="L2-01", level=2, new=""),
            _lesson(id="L3-01", level=3, new=""),
            _lesson(id="L4-01", level=4, new=""),
        ]
    ) == [
        "Pashto-specific letters never practised in any lesson: ټ ډ ړ ږ ښ ګ ڼ څ ځ ۍ ې ئ ؤ"
    ]


def _only(errors, needle):
    return any(needle in e for e in errors)


def test_linter_catches_untypeable_forbidden_latin_and_digit_problems():
    assert _only(
        _errors([_lesson(drill="بتٸ")]), "cannot be typed"
    )  # ٸ (U+0678) is not on any key of the layout
    assert _only(
        _errors([_lesson(drill="بتگ")]), "Urdu-only"
    )  # گ is typeable (AltGr) but not Pashto
    assert _only(
        _errors([_lesson(drill="بتa")]), "Latin letters or Latin/Arabic-Indic digits"
    )
    assert _only(
        _errors([_lesson(drill="بت1")]), "Latin letters or Latin/Arabic-Indic digits"
    )
    assert not _only(
        _errors([_lesson(drill="بت۱", new="بت")]), "digits"
    )  # Pashto-style digits are fine


def test_linter_catches_non_canonical_unicode_and_spacing():
    assert _only(
        _errors([_lesson(drill="ا\u0654ب", new="اب")]), "canonical"
    )  # decomposed hamza letter
    assert _only(
        _errors([_lesson(drill="\u06c0ب", new="هب")]), "canonical"
    )  # ۀ must be written ه + ٔ
    assert _only(_errors([_lesson(drill="با  ت", new="بات")]), "spaces")


def test_linter_enforces_the_beginner_progression():
    assert _only(
        _errors([_lesson(drill="بتل", new="بت")]), "before they are introduced"
    )  # ل was not announced
    assert _only(
        _errors([_lesson(), _lesson(id="L1-02", new="ت", drill="بت")]),
        "already introduced",
    )
    assert _only(_errors([_lesson(new="بتس")]), "do not appear")


def test_linter_catches_structure_and_locale_problems():
    assert _only(_errors([_lesson(id="B1")]), "id must look like")
    assert _only(_errors([_lesson(), _lesson()]), "duplicate id")
    assert _only(_errors([_lesson(level=2)]), "level must be")
    assert _only(_errors([_lesson(title="")]), "title and intro")
    assert _only(_errors([_lesson(status="done")]), "status")
    assert _only(_errors([_lesson(text="بت")]), "exactly one of")
    assert _only(_errors([_lesson(drill="")]), "exactly one of")
    assert _only(_errors([_lesson(drill="بب", new="ب")]), "two different")
    assert _only(_errors([_lesson(length=10)]), "at least 30")
    assert _only(_errors([_lesson(pass_accuracy=30)]), "pass_accuracy")
    assert _only(
        _errors([_lesson()], {"en": {}}),
        "missing locale key lesson.L1-01.title in 'en'",
    )
    assert _only(_errors([]), "level 1 has no lessons")


def test_linter_reports_drafts_as_a_warning():
    report = lint_lessons([_lesson()], LAYOUT)
    assert report.stats["draft"] == 1 and any(
        "drafts awaiting native-speaker review" in w for w in report.warnings
    )


def test_pool_linter_catches_problems():
    assert _only(lint_pool({"words": ["کور", "کور"]}, LAYOUT).errors, "duplicate")
    assert _only(lint_pool({"sentences": ["لنډ"]}, LAYOUT).errors, "length")
    assert _only(lint_pool({"words": ["abc"]}, LAYOUT).errors, "Latin")
    assert _only(lint_pool({"poems": ["کور"]}, LAYOUT).errors, "unknown category")
    assert any("empty" in w for w in lint_pool({"literature": []}, LAYOUT).warnings)


def test_lint_tool_command_line_succeeds_on_the_shipped_content():
    run = subprocess.run(
        [sys.executable, str(ROOT / "tools/lint_content.py")],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0 and "0 error(s)" in run.stdout
