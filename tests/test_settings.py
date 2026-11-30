"""Stage 7: settings validation / persistence, sound rules, progress safety."""

import pathlib
import sqlite3
import sys
import tempfile
from datetime import date, timedelta

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()

from app.core.constants import DEFAULT_SETTINGS  # noqa: E402
from app.core.settings_schema import SPECS, sanitize  # noqa: E402
from app.core.sounds import TONES, SoundPlayer  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.database.repositories import SettingsRepo  # noqa: E402
from app.database.safety import backup_database, open_database  # noqa: E402
from app.services.progress_service import ProgressService  # noqa: E402
from app.services.settings_service import SettingsService  # noqa: E402


def _svc(db=None):
    db = db or Database(":memory:")
    return SettingsService(SettingsRepo(db)), db


# ---- validation ---------------------------------------------------------------------------------------
def test_every_setting_has_a_spec_and_every_default_passes_its_own_spec():
    assert set(SPECS) == set(DEFAULT_SETTINGS)
    for k, v in DEFAULT_SETTINGS.items():
        assert sanitize(k, v) == v, k


def test_sanitize_clamps_numbers_and_rejects_wrong_types_and_choices():
    assert (
        sanitize("font_size", 9999) == 48
        and sanitize("font_size", -5) == 12
        and sanitize("font_size", 22.7) == 22
    )
    assert (
        sanitize("font_size", "big") == DEFAULT_SETTINGS["font_size"]
        and sanitize("font_size", True) == DEFAULT_SETTINGS["font_size"]
    )
    assert (
        sanitize("daily_goal_minutes", 0) == 1
        and sanitize("daily_goal_minutes", 1000) == 240
    )
    assert sanitize("theme", "neon") == "light" and sanitize("theme", "dark") == "dark"
    assert sanitize("input_mode", "magic") == "physical"
    assert (
        sanitize("sound", "yes") is True
        and sanitize("sound", 1) is True
        and sanitize("sound", True) is True
    )
    assert (
        sanitize("font_family", "  Noto Naskh Arabic ") == "Noto Naskh Arabic"
        and len(sanitize("font_family", "x" * 500)) == 100
    )
    assert sanitize("font_family", 5) == ""


def test_damaged_stored_values_are_cleaned_when_loaded_and_old_keys_are_ignored():
    db = Database(":memory:")
    repo = SettingsRepo(db)
    for k, v in (
        ("font_size", 9999),
        ("theme", "neon"),
        ("sound", "yes"),
        ("accept_latin", True),
        ("daily_goal_minutes", 30),
    ):
        repo.save(k, v)
    s = SettingsService(repo)
    assert (
        s.get("font_size") == 48
        and s.get("theme") == "light"
        and s.get("sound") is True
        and s.get("daily_goal_minutes") == 30
    )
    assert s.get("accept_latin") is None  # a removed setting does not come back


# ---- service ------------------------------------------------------------------------------------------
def test_set_validates_persists_and_announces_changes():
    s, db = _svc()
    seen = []
    s.changed.connect(seen.append)
    s.set("font_size", 500)
    assert s.get("font_size") == 48 and seen == ["font_size"]
    s.set("font_size", 48)
    assert seen == ["font_size"]  # same value: nothing happens
    s.set("theme", "dark")
    assert (
        SettingsService(SettingsRepo(db)).get("theme") == "dark"
    )  # a new service ("restart") reads it back
    assert SettingsService(SettingsRepo(db)).get("font_size") == 48


def test_set_rejects_unknown_setting_names():
    s, _ = _svc()
    try:
        s.set("no_such_setting", 1)
        raise AssertionError("expected KeyError")
    except KeyError:
        pass


def test_reset_restores_defaults_announces_only_what_changed_and_keeps_progress():
    s, db = _svc()
    s.set("theme", "dark")
    s.set("sound", False)
    s.set("stop_on_error", True)
    ps = ProgressService(db)
    ps.record_session(
        "practice",
        "pashto",
        {
            "wpm": 20,
            "accuracy": 90,
            "correct_characters": 9,
            "incorrect_characters": 1,
            "total_characters": 10,
            "duration": 30,
        },
    )
    seen = []
    s.changed.connect(seen.append)
    s.reset()
    assert sorted(seen) == ["sound", "stop_on_error", "theme"]
    assert all(s.get(k) == v for k, v in DEFAULT_SETTINGS.items())
    assert (
        SettingsService(SettingsRepo(db)).get("theme") == "light"
    )  # the reset is saved too
    assert ps.summary()["sessions"] == 1  # statistics untouched


# ---- sound ---------------------------------------------------------------------------------------------
class _Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def _player(**flags):
    calls = []
    values = {"sound": True, "sound_errors": True, "sound_complete": True, **flags}
    clock = _Clock()
    return (
        SoundPlayer(
            values.get, backend=lambda f, ms: calls.append((f, ms)), clock=clock
        ),
        calls,
        clock,
    )


def test_nothing_plays_when_sound_is_off():
    p, calls, _ = _player(sound=False)
    assert p.play("error") is False and p.play("complete") is False and calls == []


def test_error_and_completion_tones_follow_their_own_switches():
    p, calls, _ = _player(sound_errors=False)
    assert (
        p.play("error") is False
        and p.play("complete") is True
        and calls == [TONES["complete"]]
    )
    p, calls, _ = _player(sound_complete=False)
    assert (
        p.play("complete") is False
        and p.play("error") is True
        and calls == [TONES["error"]]
    )
    assert (
        TONES["error"][0] < TONES["complete"][0]
    )  # a mistake sounds lower than a success


def test_fast_typing_does_not_pile_up_tones():
    p, calls, clock = _player()
    assert p.play("error") is True
    clock.t += 0.02
    assert p.play("error") is False  # too soon after the last one
    clock.t += 0.2
    assert p.play("error") is True and len(calls) == 2
    assert p.play("complete") is True  # kinds are throttled independently


# ---- progress safety ------------------------------------------------------------------------------------
def test_a_healthy_database_is_opened_unchanged():
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"
        db = Database(path)
        SettingsRepo(db).save("theme", "dark")
        db.close()
        db2, recovered = open_database(path)
        try:
            assert recovered is None and SettingsRepo(db2).load()["theme"] == "dark"
        finally:
            db2.close()


def test_a_file_that_is_not_a_database_is_set_aside_not_deleted_and_a_fresh_one_is_created():
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"
        junk = b"this is not a database " * 100
        path.write_bytes(junk)
        db, recovered = open_database(path)
        moved = pathlib.Path(recovered)
        assert (
            moved.read_bytes() == junk and ".damaged-" in moved.name
        )  # the user's file is kept
        SettingsRepo(db).save("theme", "dark")  # the new database works
        assert SettingsRepo(db).load() == {"theme": "dark"} and db.schema_version == 2
        db.close()


def test_a_real_database_with_corrupted_pages_is_set_aside_and_replaced():
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"
        db = Database(path)
        for i in range(300):
            SettingsRepo(db).save(f"k{i}", "v" * 50)
        db.close()
        for extra in ("-wal", "-shm"):
            pathlib.Path(str(path) + extra).unlink(missing_ok=True)
        raw = bytearray(path.read_bytes())
        raw[100:4096] = b"\xff" * (4096 - 100)  # destroy the schema page
        path.write_bytes(bytes(raw))
        db2, recovered = open_database(path)
        assert recovered is not None and pathlib.Path(recovered).read_bytes()[
            100:4096
        ] == b"\xff" * (
            4096 - 100
        )  # kept as it was
        assert SettingsRepo(db2).load() == {}  # a clean database again
        db2.close()


def test_daily_backup_is_a_usable_copy_made_once_per_day():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(pathlib.Path(tmp) / "pashtotype.db")
        try:
            SettingsRepo(db).save("theme", "dark")
            folder = pathlib.Path(tmp) / "backups"
            today = date(2026, 11, 8)

            first = backup_database(db, folder, today)

            assert first is not None and first.name == "pashtotype-20261108.db"
            assert backup_database(db, folder, today) is None

            backup_conn = sqlite3.connect(first)
            try:
                rows = backup_conn.execute(
                    "SELECT setting_key, setting_value FROM Settings"
                ).fetchall()
                assert dict(rows) == {"theme": '"dark"'}
            finally:
                backup_conn.close()
        finally:
            db.close()


def test_only_the_newest_backups_are_kept():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(pathlib.Path(tmp) / "pashtotype.db")
        try:
            folder = pathlib.Path(tmp) / "backups"

            for i in range(6):
                backup_database(
                    db,
                    folder,
                    date(2026, 11, 1) + timedelta(days=i),
                    keep=3,
                )

            assert [p.name for p in sorted(folder.glob("*.db"))] == [
                "pashtotype-20261104.db",
                "pashtotype-20261105.db",
                "pashtotype-20261106.db",
            ]
        finally:
            db.close()


def test_app_context_reports_a_recovered_database_and_provides_sounds():
    from app.services.context import build_context

    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "pashtotype.db"
        path.write_bytes(b"garbage" * 50)
        ctx = build_context(path)
        assert (
            ctx.recovered_from
            and ".damaged-" in ctx.recovered_from
            and ctx.sound_service is not None
            and ctx.settings.get("theme") == "light"
        )
        ctx.db.close()
        ok = build_context(path)
        assert ok.recovered_from is None
        ok.db.close()


def test_file_paths_and_version_numbers_keep_their_digits_in_pashto():
    from app.i18n.translator import Raw, Translator

    t = Translator()
    path = "C:\\Users\\Ali\\AppData\\Roaming\\PashtoType\\pashtotype.db.damaged-20261114-023819"
    t.set_language("ps")
    shown = t.tr("db.recovered_text", path=Raw(path))
    assert path in shown and "۲۰۲۶" not in shown  # the path is exactly what is on disk
    assert t.tr("about.name", app="PashtoType", ver=Raw("0.9.0")) == "\u0686\u0627\u0628\u06a9\u200c\u0646\u0648\u064a\u0633 \u067e\u069a\u062a\u0648"
    assert t.tr("dashboard.goal_value", done=5, goal=10).startswith(
        "۵"
    )  # ordinary numbers are still localized
    t.set_language("en")
    assert path in t.tr("db.recovered_text", path=Raw(path))
