"""Stage 6: practice / speed test results, statistics, database upgrade."""

import pathlib
import sqlite3
import sys
import tempfile
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()

from app.database.connection import SCHEMA_VERSION, Database  # noqa: E402
from app.engine.statistics_engine import is_personal_best  # noqa: E402
from app.engine.typing_engine import TypingEngine  # noqa: E402
from app.i18n.formatting import fmt_duration, fmt_result  # noqa: E402
from app.i18n.translator import translator  # noqa: E402
from app.services.content_service import ContentService  # noqa: E402
from app.services.progress_service import ProgressService  # noqa: E402


def _y(text):
    return text.replace("\u06cc", "\u064a")


def _res(wpm=30.0, raw=36.0, acc=90.0, correct=54, wrong=6, uncorrected=1, dur=60.0):
    return {
        "wpm": wpm,
        "raw_wpm": raw,
        "accuracy": acc,
        "correct_characters": correct,
        "incorrect_characters": wrong,
        "total_characters": correct + wrong,
        "uncorrected_errors": uncorrected,
        "remaining": 0,
        "duration": dur,
    }


def _service():
    return ProgressService(Database(":memory:"))


# ---- database upgrade ---------------------------------------------------------------------------
V1_SCHEMA = """CREATE TABLE TypingSessions(id INTEGER PRIMARY KEY, session_type TEXT NOT NULL, language TEXT, wpm REAL, raw_wpm REAL DEFAULT 0,
 accuracy REAL, correct_characters INTEGER, incorrect_characters INTEGER, total_characters INTEGER DEFAULT 0, duration REAL, created_at TEXT NOT NULL);
CREATE TABLE DailyProgress(id INTEGER PRIMARY KEY, date TEXT UNIQUE NOT NULL, practice_duration REAL DEFAULT 0, completed_lessons INTEGER DEFAULT 0,
 total_characters INTEGER DEFAULT 0, error_count INTEGER DEFAULT 0);"""


def test_a_version_1_database_is_upgraded_without_losing_data():
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"
        old = sqlite3.connect(path)
        old.executescript(V1_SCHEMA)
        old.execute(
            "INSERT INTO TypingSessions(session_type,wpm,accuracy,correct_characters,incorrect_characters,duration,created_at) VALUES('practice',20,95,50,3,60,'2026-11-01T10:00:00')"
        )
        old.execute(
            "INSERT INTO DailyProgress(date,practice_duration,total_characters,error_count) VALUES('2026-11-01',60,53,3)"
        )
        old.execute("PRAGMA user_version=1")
        old.commit()
        old.close()
        db = Database(path)
        assert db.schema_version == SCHEMA_VERSION == 2
        assert "uncorrected_errors" in {
            r["name"] for r in db.query("PRAGMA table_info(TypingSessions)")
        }
        assert "sessions" in {
            r["name"] for r in db.query("PRAGMA table_info(DailyProgress)")
        }
        row = db.query("SELECT * FROM TypingSessions")[0]
        assert (
            row["wpm"] == 20 and row["uncorrected_errors"] == 0
        )  # old data kept, new column defaults to 0
        ProgressService(db).record_session(
            "practice", "pashto", _res()
        )  # and new results can be saved
        db.close()

        reopened_db = Database(path)
        try:
            assert (
                reopened_db.query("SELECT COUNT(*) n FROM TypingSessions")[0]["n"] == 2
            )
        finally:
            reopened_db.close()


# ---- results stored and aggregated ----------------------------------------------------------------
def test_totals_and_filters_by_session_kind():
    ps = _service()
    ps.record_session(
        "lesson", "pashto", _res(wpm=20, raw=24, acc=80, correct=40, wrong=10)
    )
    ps.record_session(
        "practice", "pashto", _res(wpm=30, raw=36, acc=90, correct=54, wrong=6)
    )
    ps.record_session(
        "speed_test", "pashto", _res(wpm=40, raw=44, acc=98, correct=88, wrong=2)
    )
    allk = ps.summary()
    assert (
        allk["sessions"] == 3
        and allk["best_wpm"] == 40
        and abs(allk["avg_wpm"] - 30) < 1e-9
        and abs(allk["avg_raw_wpm"] - 34.6666666) < 1e-4
    )
    assert (
        allk["total_chars"] == 50 + 60 + 90
        and allk["total_errors"] == 10 + 6 + 2
        and allk["best_accuracy"] == 98
    )
    only = ps.summary("practice")
    assert only["sessions"] == 1 and only["avg_wpm"] == 30 and only["total_errors"] == 6
    assert (
        ps.summary("lesson")["avg_accuracy"] == 80
        and ps.summary("nothing")["sessions"] == 0
    )


def test_empty_database_gives_zero_statistics():
    s = _service().summary()
    assert (
        s["sessions"] == 0
        and s["avg_wpm"] == 0
        and s["total_chars"] == 0
        and s["best_accuracy"] == 0
    )


def test_history_is_oldest_first_and_limited_and_best_speed_per_kind():
    ps = _service()
    for w in (10, 20, 30, 40):
        ps.record_session(
            "speed_test" if w % 20 == 0 else "practice", "pashto", _res(wpm=w)
        )
    assert [r["wpm"] for r in ps.sessions.history(3)] == [20, 30, 40]
    assert [r["wpm"] for r in ps.sessions.history(10, "speed_test")] == [20, 40]
    assert (
        ps.sessions.best_wpm("speed_test") == 40
        and ps.sessions.best_wpm("practice") == 30
        and ps.sessions.best_wpm("lesson") == 0
    )
    assert [r["wpm"] for r in ps.sessions.recent(2)] == [40, 30]


def test_raw_speed_and_uncorrected_errors_are_stored():
    ps = _service()
    e = TypingEngine("abcde")
    for ch in "abXde":
        e.type_char(ch)
    ps.record_session("practice", "pashto", e.result(60))
    row = ps.sessions.recent(1)[0]
    assert (
        row["raw_wpm"] == 1.0
        and abs(row["wpm"] - 0.8) < 1e-9
        and row["uncorrected_errors"] == 1
        and row["incorrect_characters"] == 1
    )


def test_daily_activity_accumulates_and_empty_days_are_zero():
    ps = _service()
    ps.record_session("practice", "pashto", _res(dur=120, correct=90, wrong=10))
    ps.record_session(
        "lesson", "pashto", _res(dur=60, correct=45, wrong=5), "pashto/L1-01", True
    )
    days = ps.daily.daily(4)
    assert (
        len(days) == 4
        and [d["seconds"] for d in days[:3]] == [0.0, 0.0, 0.0]
        and days[3]["date"] == date.today().isoformat()
    )
    today = days[3]
    assert (
        today["seconds"] == 180
        and today["chars"] == 150
        and today["errors"] == 15
        and today["sessions"] == 2
        and today["lessons"] == 1
    )
    assert ps.summary()["today_seconds"] == 180


def test_learning_progress_per_level():
    ps = _service()
    lessons = ContentService(type("S", (), {"get": lambda self, k: None})()).lessons()
    ps.record_session("lesson", "pashto", _res(), lessons[0].key, True)
    ps.record_session(
        "lesson", "pashto", _res(), lessons[1].key, False
    )  # attempted but not completed
    progress = ps.level_progress(lessons)
    assert progress == {
        1: (1, 14),
        2: (0, 8),
        3: (0, 6),
        4: (0, 9),
    } and ps.completed_keys() == {lessons[0].key}


def test_personal_best_needs_an_earlier_result_to_beat():
    assert (
        is_personal_best(35, 30) is True
        and is_personal_best(30, 30) is False
        and is_personal_best(10, 30) is False
    )
    assert is_personal_best(35, 0) is False  # the very first result is not a "record"


# ---- completion summaries in both languages --------------------------------------------------------------
def test_result_summary_shows_net_and_raw_speed_in_english():
    res = _res(wpm=30.04, raw=36.0, acc=83.33, correct=54, wrong=2, dur=65)
    assert (
        fmt_result(res)
        == "30.0 WPM net (36.0 raw)  ·  83.3% accuracy  ·  2 errors  ·  56 characters  ·  1m 05s"
    )
    assert fmt_duration(3725) == "1h 02m" and fmt_duration(42) == "42s"


def test_result_summary_in_pashto_uses_pashto_digits():
    translator.set_language("ps")
    try:
        res = _res(wpm=30.04, raw=36.0, acc=83.33, correct=54, wrong=2, dur=65)
        assert fmt_result(res) == _y(
            "۳۰٫۰ کلمې/دقیقه خالصه (۳۶٫۰ خامه)  ·  دقت ۸۳٫۳٪  ·  ۲ تېروتنې  ·  ۵۶ توري  ·  ۱ دقیقې او ۵ ثانیې"
        )
        assert fmt_duration(42) == _y("۴۲ ثانیې")
    finally:
        translator.set_language("en")


def test_all_live_panel_cards_have_tooltips_and_the_new_texts_exist():
    import json

    for code in ("en", "ps"):
        loc = json.loads(
            (ROOT / f"app/i18n/locales/{code}.json").read_text(encoding="utf-8")
        )
        for card in ("time", "wpm", "accuracy", "errors", "remaining"):
            assert f"typing.{card}" in loc and f"typing.{card}_tip" in loc, (code, card)
        for key in (
            "speed.record",
            "speed.col.raw",
            "stats.series_net",
            "stats.series_raw",
            "dashboard.goal_reached",
            "stats.history",
        ):
            assert key in loc, (code, key)
