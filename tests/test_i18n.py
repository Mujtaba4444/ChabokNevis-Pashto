import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()
from PySide6.QtCore import (
    Qt,
)  # noqa: E402  (the real one, or the fake when Qt is not installed)

LOCALES = ROOT / "app" / "i18n" / "locales"
PLACEHOLDER = re.compile(r"\{(\w+)(?::[^}]*)?\}")


def _load_all():
    return {
        p.stem: json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(LOCALES.glob("*.json"))
    }


def _keys(d):
    return {k for k in d if k != "_meta"}


def test_every_locale_has_the_same_keys_and_placeholders_as_english():
    locales = _load_all()
    en = locales["en"]
    for code, data in locales.items():
        assert _keys(data) == _keys(en), (code, sorted(_keys(data) ^ _keys(en)))
        for k in _keys(en):
            if (
                k == "lesson.code"
            ):  # shown as "L1-01" in English, as level-number elsewhere; all three values are always passed
                assert set(PLACEHOLDER.findall(data[k])) <= {"id", "level", "num"}, (
                    code,
                    k,
                )
            else:
                assert set(PLACEHOLDER.findall(data[k])) == set(
                    PLACEHOLDER.findall(en[k])
                ), (code, k)
            assert data[k].strip(), (code, k)


def test_locale_meta_is_complete():
    for code, data in _load_all().items():
        for field in (
            "code",
            "native",
            "rtl",
            "digits",
            "qt_locale",
            "fonts",
            "font_size",
        ):
            assert field in data["_meta"], (code, field)


def _source_keys():
    keys = set()
    pats = [
        r'\btr\(\s*"([\w.]+)"',
        r'\btlabel\(\s*"([\w.]+)"',
        r'\bStatCard\(\s*"([\w.]+)"',
        r'\.bind\([^,\n]+,\s*"([\w.]+)"',
        r'\bbind_combo\([^,\n]+,\s*"([\w.{}]+)"',
    ]
    for p in (ROOT / "app").rglob("*.py"):
        text = p.read_text(encoding="utf-8")
        for pat in pats:
            keys.update(re.findall(pat, text))
    return keys


def test_every_key_used_in_code_exists():
    en = _load_all()["en"]
    missing = [k for k in _source_keys() if "{" not in k and k not in en]
    assert not missing, missing


def test_dynamic_key_families_exist():
    en = _load_all()["en"]
    fams = (
        [
            f"nav.{k}"
            for k in (
                "dashboard",
                "learn",
                "practice",
                "speed_test",
                "games",
                "statistics",
                "settings",
                "about",
            )
        ]
        + [f"level.{i}" for i in range(1, 4)]
        + [f"session.{s}" for s in ("lesson", "practice", "speed_test")]
        + [
            f"finger.{f}"
            for f in ("L5", "L4", "L3", "L2", "R2", "R3", "R4", "R5", "TL", "TR")
        ]
        + [f"speed.dur.{s}" for s in (30, 60, 180, 300)]
        + [f"practice.dur.{s}" for s in (0, 60, 120, 180, 300)]
        + [
            f"practice.cat.{c}"
            for c in (
                "characters",
                "words",
                "sentences",
                "paragraphs",
                "literature",
                "educational",
                "conversation",
                "custom",
            )
        ]
        + [f"practice.diff.{i}" for i in (1, 2, 3)]
        + ["theme.light", "theme.dark"]
        + [
            f"settings.section.{c}"
            for c in (
                "language",
                "appearance",
                "typing",
                "keyboard",
                "sound",
                "goal",
                "maintenance",
            )
        ]
        + [
            f"settings.{c}"
            for c in (
                "theme",
                "font",
                "font_size",
                "preview",
                "font_auto",
                "font_auto_tip",
                "input_mode",
                "input_mode_tip",
                "strict",
                "strict_tip",
                "stop_on_error",
                "stop_on_error_tip",
                "show_hint",
                "show_keyboard",
                "show_hands",
                "show_altgr",
                "layout",
                "sound",
                "sound_tip",
                "sound_errors",
                "sound_complete",
                "goal",
                "reset",
                "reset_tip",
                "reset_title",
                "reset_text",
            )
        ]
        + [
            "common.yes",
            "common.no",
            "common.ok",
            "db.recovered_title",
            "db.recovered_text",
        ]
        + [
            f"speed.col.{c}"
            for c in ("date", "duration", "wpm", "raw", "accuracy", "errors", "chars")
        ]
        + [
            f"stats.{c}"
            for c in (
                "total_time",
                "sessions",
                "lessons",
                "avg_wpm",
                "best_wpm",
                "avg_raw",
                "avg_acc",
                "best_acc",
                "chars",
                "errors",
                "week_month",
            )
        ]
        + [f"stats.filter.{c}" for c in ("all", "lesson", "practice", "speed_test")]
        + ["stats.col.type", "stats.progress_title", "stats.level_progress"]
    )
    assert [k for k in fams if k not in en] == []


def test_no_hardcoded_english_ui_strings_left():
    """Widgets must get their text from translation keys, not from string literals."""
    bad = []
    pats = [
        r'QLabel\(\s*f?"[A-Za-z]',
        r'QPushButton\(\s*f?"[A-Za-z]',
        r'\blabel\(\s*f?"[A-Za-z]',
        r'set(?:Text|ToolTip|WindowTitle|PlaceholderText)\(\s*f?"[A-Za-z]',
        r'addItem\(\s*"[A-Za-z]',
    ]
    for p in (ROOT / "app" / "ui").rglob("*.py"):
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if any(re.search(x, line) for x in pats):
                bad.append(f"{p.name}:{n}: {line.strip()}")
    assert not bad, "\n".join(bad)


# ---- behaviour of the translator (uses a temporary right-to-left test locale) ----------
class _W:
    def __init__(self):
        self.text = ""
        self.tip = ""

    def setText(self, t):
        self.text = t

    def setToolTip(self, t):
        self.tip = t


TEST_LOCALE = {
    "_meta": {
        "code": "xx",
        "native": "Test",
        "rtl": True,
        "digits": "persian",
        "qt_locale": "ps_AF",
        "fonts": ["Vazirmatn"],
        "font_size": 11,
    },
    "nav.settings": "SET",
    "settings.strict_tip": "TIP",
    "speed.result": "{wpm}|{acc}%",
    "time.ms": "{m}:{s}",
}


class _Locale:
    def __enter__(self):
        self.path = LOCALES / "xx.json"
        self.path.write_text(
            json.dumps(TEST_LOCALE, ensure_ascii=False), encoding="utf-8"
        )
        from app.i18n.translator import Translator

        return Translator()

    def __exit__(self, *a):
        self.path.unlink()


def test_default_engine_language_and_language_list():
    from app.i18n.translator import Translator

    t = Translator()
    assert t.code == "en" and t.available()[0] == ("en", "English")


def test_live_switch_updates_bound_widgets_and_direction():
    with _Locale() as t:
        w = _W()
        t.bind(w, "nav.settings")
        t.bind(w, "settings.strict_tip", "setToolTip")
        assert w.text == "Settings"
        t.set_language("xx")
        assert (
            w.text == "SET"
            and w.tip == "TIP"
            and t.is_rtl
            and t.direction() == Qt.RightToLeft
        )
        t.set_language("en")
        assert w.text == "Settings" and not t.is_rtl and t.direction() == Qt.LeftToRight


def test_watchers_run_and_unknown_code_falls_back():
    with _Locale() as t:
        calls = []
        t.watch(lambda: calls.append(t.code))
        t.set_language("xx")
        assert t.set_language("nope") == "en"
        assert calls == ["en", "xx", "en"]


def test_persian_style_digits_only_where_the_locale_asks_for_them():
    with _Locale() as t:
        assert t.tr("dashboard.goal_value", done=5, goal=10) == "5 / 10 min"
        t.set_language("xx")
        assert t.tr("speed.result", wpm="32.5", acc="94.1") == "۳۲٫۵|۹۴٫۱٪"
        assert t.tr("time.ms", m=3, s=7) == "۳:۷"
        assert (
            t.tr("nav.about") == "About"
        )  # key missing in the locale: falls back to English


def test_missing_key_falls_back_to_default_then_key():
    from app.i18n.translator import Translator

    t = Translator()
    assert (
        t.tr("no.such.key") == "no.such.key" and t.tr("no.such.key", default="x") == "x"
    )


def test_language_choice_persists():
    from app.core.constants import DEFAULT_LANGUAGE, DEFAULT_SETTINGS
    from app.database.connection import Database
    from app.database.repositories import SettingsRepo
    from app.services.settings_service import SettingsService

    assert DEFAULT_SETTINGS["ui_language"] == DEFAULT_LANGUAGE
    db = Database(":memory:")
    assert SettingsService(SettingsRepo(db)).get("ui_language") == DEFAULT_LANGUAGE
    SettingsService(SettingsRepo(db)).set("ui_language", "ps")
    assert SettingsService(SettingsRepo(db)).get("ui_language") == "ps"


# ---- Stage 2: the Pashto interface ----------------------------------------------------
FORBIDDEN_LETTERS = "گیكىٹڈڑںےہھۃ"  # Persian / Arabic / Urdu letters that are not part of the Pashto convention used here


def _y(text):
    """Expected strings are written with the convention yeh = ي (U+064A)."""
    return text.replace("\u06cc", "\u064a")


ALLOWED_LATIN = re.compile(
    r"SQLite|F11|Backspace|Language|PashtoType|AltGr|Alt|Shift|\{[^}]*\}"
)


def test_pashto_locale_meta():
    meta = _load_all()["ps"]["_meta"]
    assert (
        meta["native"] == "پښتو"
        and meta["rtl"] is True
        and meta["digits"] == "persian"
        and meta["qt_locale"] == "ps_AF"
    )
    assert "draft" in meta["status"]


def test_pashto_orthography_convention_and_no_stray_english():
    ps = _load_all()["ps"]
    for k in _keys(ps):
        forbidden = (
            FORBIDDEN_LETTERS.replace("ی", "")
            if k.startswith("lesson.L1-05.") or k == "app.brand"
            else FORBIDDEN_LETTERS
        )  # that lesson explains both yeh letters
        bad = [c for c in ps[k] if c in forbidden]
        assert not bad, (
            k,
            bad,
        )  # yeh = ي, kaf = ک, gaf = ګ; no Urdu/Persian-only letters
        assert not re.search(r"[A-Za-z]{2,}", ALLOWED_LATIN.sub("", ps[k])), (k, ps[k])


def test_pashto_text_uses_real_pashto_letters():
    blob = "".join(v for k, v in _load_all()["ps"].items() if k != "_meta")
    assert all(
        c in blob for c in "ټښګېۍځ"
    )  # Pashto-specific letters occur in the interface text
    assert "چابک‌نویس پښتو" in _load_all()["ps"]["app.brand"]


def test_pashto_is_the_default_language_and_unknown_codes_fall_back_to_it():
    from app.core.constants import DEFAULT_LANGUAGE
    from app.i18n.translator import Translator

    t = Translator()
    assert DEFAULT_LANGUAGE == "ps" and ("ps", "پښتو") in t.available()
    assert (
        t.resolve("ps", DEFAULT_LANGUAGE) == "ps"
        and t.resolve("en", DEFAULT_LANGUAGE) == "en"
    )
    # fa_AF is now a valid Dari interface language, it won't fall back to ps
    assert (
        t.resolve("fa_AF", DEFAULT_LANGUAGE) == "fa_AF"
        and t.resolve(None, DEFAULT_LANGUAGE) == "ps"
    )
    # An unknown code should fall back to ps
    assert t.resolve("xx", DEFAULT_LANGUAGE) == "ps"


def test_switching_between_pashto_and_english_changes_text_and_direction():
    from app.i18n.translator import Translator

    t, w = Translator(), _W()
    t.bind(w, "nav.settings")
    t.set_language("ps")
    assert (
        w.text == _y("تنظیمات")
        and t.is_rtl
        and t.direction() == Qt.RightToLeft
        and t.meta()["font_size"] == 11
    )
    t.set_language("en")
    assert w.text == "Settings" and not t.is_rtl and t.direction() == Qt.LeftToRight


def test_pashto_numbers_use_persian_style_digits_decimal_and_percent():
    from app.i18n.translator import Translator

    t = Translator()
    t.set_language("ps")
    assert t.tr("dashboard.goal_value", done=5, goal=10) == _y("۵ / ۱۰ دقیقې")
    assert t.tr("speed.result", wpm="32.5", raw="36.0", acc="94.1") == _y(
        "۳۲٫۵ کلمې/دقیقه خالصه  ·  ۳۶٫۰ کلمې/دقیقه خامه  ·  دقت ۹۴٫۱٪"
    )
    assert t.tr("time.ms", m=3, s=7) == _y("۳ دقیقې او ۷ ثانیې")
    assert t.tr("lesson.code", id="L1-01", level=1, num="01") == "۱-۰۱"
