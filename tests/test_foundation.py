"""Stage 1: identity, separation from PersianType, database schema, safe empty states."""

import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()


def test_identity_constants():
    from app.core import constants as c

    assert (
        c.APP_NAME == "ChabokNevis Pashto"
        and c.DB_FILENAME == "pashtotype.db"
        and c.APP_ID == "ChabokNevis.PashtoType"
    )
    assert c.CONTENT_ID == "pashto" and sorted(c.LEVELS) == [
        1,
        2,
        3,
    ]  # Beginner / Intermediate / Advanced


def test_data_folder_is_separate_from_persiantype():
    from app.core.config import user_data_dir

    old = os.environ.get("APPDATA")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["APPDATA"] = tmp
        try:
            folder = user_data_dir()
            assert (
                folder.name == "PashtoType"
                and folder.parent == pathlib.Path(tmp)
                and folder.is_dir()
            )
        finally:
            if old is None:
                os.environ.pop("APPDATA")
            else:
                os.environ["APPDATA"] = old


def test_no_references_to_persiantype_or_its_data_in_code():
    banned = re.compile(
        r"persiantype|persian_windows|iranian_persian|content_variant", re.I
    )
    hits = []
    for base in (ROOT / "app", ROOT / "packaging", ROOT / "main.py", ROOT / "tools"):
        files = (
            [base] if base.is_file() else list(base.rglob("*")) if base.exists() else []
        )
        for p in files:
            if p.is_file() and p.suffix in (".py", ".spec", ".json"):
                for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                    if banned.search(line):
                        hits.append(f"{p.relative_to(ROOT)}:{n}: {line.strip()}")
    assert not hits, "\n".join(hits)


def test_no_persian_content_shipped():
    assert (
        not (ROOT / "content/dari").exists()
        and not (ROOT / "content/iranian_persian").exists()
        and not (ROOT / "content/shared").exists()
    )


def test_database_schema_and_version():
    from app.database.connection import SCHEMA_VERSION, Database

    db = Database(":memory:")
    tables = {
        r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {
        "Users",
        "Lessons",
        "LessonProgress",
        "TypingSessions",
        "DailyProgress",
        "Settings",
    } <= tables
    cols = {r["name"] for r in db.query("PRAGMA table_info(TypingSessions)")}
    assert {
        "wpm",
        "raw_wpm",
        "accuracy",
        "correct_characters",
        "incorrect_characters",
        "total_characters",
        "uncorrected_errors",
        "duration",
    } <= cols
    assert {"error_count", "sessions"} <= {
        r["name"] for r in db.query("PRAGMA table_info(DailyProgress)")
    }
    assert db.schema_version == SCHEMA_VERSION == 2


def test_database_file_persists_between_runs():
    from app.database.connection import Database
    from app.database.repositories import SettingsRepo

    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"

        with Database(path) as db:
            SettingsRepo(db).save("theme", "dark")

        with Database(path) as db:
            assert SettingsRepo(db).load()["theme"] == "dark"


def test_session_round_trip_stores_net_raw_and_errors():
    from app.database.connection import Database
    from app.engine.typing_engine import TypingEngine
    from app.services.progress_service import ProgressService

    e = TypingEngine("abcde")
    for ch in "abXde":
        e.type_char(ch)
    res = e.result(60)
    assert (
        res["raw_wpm"] > res["wpm"]
        and res["incorrect_characters"] == 1
        and res["total_characters"] == 5
    )
    db = Database(":memory:")
    ps = ProgressService(db)
    ps.record_session("practice", "pashto", res)
    row = ps.sessions.recent(1)[0]
    assert (
        row["language"] == "pashto"
        and row["total_characters"] == 5
        and row["incorrect_characters"] == 1
    )
    assert (
        abs(row["raw_wpm"] - res["raw_wpm"]) < 1e-9
        and abs(row["wpm"] - res["wpm"]) < 1e-9
    )
    day = db.query("SELECT * FROM DailyProgress")[0]
    assert day["total_characters"] == 5 and day["error_count"] == 1
    ps.record_session(
        "practice", "pashto", res
    )  # a second session the same day accumulates
    assert db.query("SELECT * FROM DailyProgress")[0]["error_count"] == 2


def test_settings_defaults():
    from app.core.constants import DEFAULT_SETTINGS

    assert (
        "content_variant" not in DEFAULT_SETTINGS
        and "accept_latin" not in DEFAULT_SETTINGS
    )
    assert (
        DEFAULT_SETTINGS["keyboard_layout"] == "pashto_afghanistan"
        and DEFAULT_SETTINGS["input_mode"] == "physical"
    )


def test_empty_content_is_safe():
    from app.services.content_service import ContentService

    class _S:
        def get(self, k):
            return None

    with tempfile.TemporaryDirectory() as tmp:  # a content folder with nothing in it
        c = ContentService(_S(), root=pathlib.Path(tmp))
        assert c.lessons() == [] and c.drill("", 50) == ""
        for cat in (
            "words",
            "sentences",
            "paragraphs",
            "literature",
            "educational",
            "conversation",
        ):
            assert c.practice_text(cat, 2, 100) == ""  # must not loop forever or raise


def test_layout_loader_finds_the_pashto_layout():
    from app.core.layouts import load_layouts

    layouts = load_layouts()
    assert (
        list(layouts) == ["pashto_afghanistan"]
        and len(layouts["pashto_afghanistan"].keys) == 47
    )


def test_packaging_spec_is_separate_and_complete():
    spec = (ROOT / "packaging/pashtotype.spec").read_text(encoding="utf-8")

    for needle in (
        'name="ChabokNevis Pashto"',
        '"content"',
        '"app/resources"',
        '"app/i18n/locales"',
        "console=False",
    ):
        assert needle in spec, needle
