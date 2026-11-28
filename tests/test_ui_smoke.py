"""Headless end-to-end tests: the whole application is driven through the fake Qt (tests/fake_qt.py).
They prove our Python logic runs end to end (pages, flows, settings, language switching, statistics, sound, recovery).
They do NOT prove that real Qt calls are valid: that needs a run on a machine with PySide6 (see docs/RELEASE_CHECKLIST.md)."""
import json
import os
import pathlib
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

FAKE = _qt_stub.install()

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

_STATE = {}


def _fake_only():
    """These tests need the fake Qt; on a machine with real PySide6 they are skipped (the checklist covers that case)."""
    if not FAKE:
        try:
            import pytest
            pytest.skip("needs the fake Qt (real PySide6 is installed)")
        except ImportError:
            pass
        return False
    return True


def _y(text):
    return text.replace("\u06cc", "\u064a")


def _loc(code):
    return json.loads((ROOT / f"app/i18n/locales/{code}.json").read_text(encoding="utf-8"))


def _window():
    """One window for all tests (the application keeps connections to the global translator, like in real use)."""
    if "win" not in _STATE:
        from app.i18n.translator import translator
        from app.services.context import build_context
        from app.ui.main_window import MainWindow
        folder = tempfile.mkdtemp()
        ctx = build_context(pathlib.Path(folder) / "pashtotype.db")
        translator.set_language("ps")
        _STATE["ctx"], _STATE["win"] = ctx, MainWindow(ctx)
        _STATE["initial_page"] = _STATE["win"].group.checkedId()
    return _STATE["win"]


def _fresh():
    """Every test starts from the same clean state: default settings, no running session, no open dialogs."""
    from PySide6.QtCore import QTimer
    win, ctx = _window(), _STATE["ctx"]
    ctx.settings.reset()
    QMessageBox.answer = QMessageBox.Yes
    QMessageBox.shown.clear()
    QTimer.pending.clear()
    for page in win.pages.values():
        if hasattr(page, "panel"):
            page.panel.stop()
    win.pages["learn"].view.panel.stop()
    win.pages["learn"].show_list()
    win.navigate("dashboard")
    return win, ctx


def _press_wrong(panel):
    """Press a key that is certainly wrong for the character expected now. Returns that Key."""
    from app.engine.text_normalizer import chars_match
    expected = panel.engine.expected
    key = next(k for k in panel.layout_obj.keys if not chars_match(expected, k.base))
    panel._on_key(key.scancode, False, False, "")
    return key


def _type(panel, text, wrong=()):
    """Type `text` on the physical keyboard (the way a learner would); characters at positions in `wrong` get a wrong key."""
    for i, ch in enumerate(text):
        if i in wrong:
            _press_wrong(panel)
        elif ch == " ":
            panel._on_key(0x39, False, False, " ")
        else:
            key, state = panel.layout_obj.locate(ch)
            panel._on_key(key.scancode, state == "shift", state == "altgr", "")


class _Clock:
    """Replaces time.monotonic inside the typing panel so speeds are predictable."""
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _with_clock():
    from app.ui.widgets import typing_panel
    clock = _Clock()
    old = typing_panel.time.monotonic
    typing_panel.time.monotonic = clock
    return clock, lambda: setattr(typing_panel.time, "monotonic", old)


# ---- start-up --------------------------------------------------------------------------------------------
def test_window_builds_every_page_in_pashto_with_a_right_to_left_layout():
    if not _fake_only():
        return
    win = _window()
    app = QApplication.instance()
    assert _STATE["initial_page"] == 0                                                         # it opens on the dashboard
    assert list(win.pages) == ["dashboard", "learn", "practice", "speed_test", "games", "statistics", "settings", "about"]
    assert app.direction == Qt.RightToLeft and "text-align: right" in app.stylesheet          # sidebar buttons follow the direction
    ps = _loc("ps")
    assert [b.text() for b in win.group._buttons] == [ps[f"nav.{k}"] for k in win.pages]


def test_every_page_opens_and_refreshes_in_both_languages_without_errors():
    if not _fake_only():
        return
    win, ctx = _fresh()
    app = QApplication.instance()
    for code, direction, align in (("en", Qt.LeftToRight, "left"), ("ps", Qt.RightToLeft, "right")):
        ctx.settings.set("ui_language", code)
        assert app.direction == direction and f"text-align: {align}" in app.stylesheet
        loc = _loc(code)
        assert [b.text() for b in win.group._buttons] == [loc[f"nav.{k}"] for k in win.pages]      # texts changed live
        for key in win.pages:
            win.navigate(key)
            assert win.stack.currentIndex() == list(win.pages).index(key) and win.group.checkedId() == win.stack.currentIndex()
    assert "dashboard.welcome" in loc and win.pages["dashboard"].level.value.text() != ""


def test_dashboard_texts_follow_the_language_live():
    if not _fake_only():
        return
    win, ctx = _fresh()
    ctx.settings.set("ui_language", "en")
    page = win.pages["dashboard"]
    assert page.sub.text() == "Next lesson: " + _loc("en")["lesson.L1-01.title"]
    ctx.settings.set("ui_language", "ps")
    assert page.sub.text().startswith(_y("راتلونکی درس:"))


# ---- lesson flow --------------------------------------------------------------------------------------
def test_lesson_flow_completes_records_progress_and_offers_the_next_lesson():
    if not _fake_only():
        return
    win, ctx = _fresh()
    ctx.settings.set("ui_language", "ps")
    learn = win.pages["learn"]
    lessons = ctx.content.lessons()
    learn.open(lessons[0])
    view = learn.view
    assert learn.stack.currentIndex() == 1 and view.title.text().startswith("۱-۰۱")          # lesson code in Pashto digits
    assert view.panel.is_running and view.panel.hint.text().startswith(_y("راتلونکی:"))
    _type(view.panel, view.panel.engine.target)
    assert lessons[0].key in ctx.progress.completed_keys() and view.next_btn.isVisible() and "✅" in view.result.text()
    learn.next_lesson(lessons[0])
    assert view.lesson is lessons[1] and view.panel.is_running
    row = ctx.progress.sessions.recent(1)[0]
    assert row["session_type"] == "lesson" and row["accuracy"] == 100 and row["language"] == "pashto"


def test_lesson_with_too_many_mistakes_is_recorded_but_not_completed():
    if not _fake_only():
        return
    win, ctx = _fresh()
    learn, lessons = win.pages["learn"], ctx.content.lessons()
    learn.open(lessons[2])
    n = len(learn.view.panel.engine.target)
    _type(learn.view.panel, learn.view.panel.engine.target, wrong=set(range(0, n, 2)))        # every second key wrong
    assert lessons[2].key not in ctx.progress.completed_keys() and not learn.view.next_btn.isVisible()
    assert "80%" in learn.view.result.text() or "۸۰٪" in learn.view.result.text()


def test_speed_challenge_needs_both_accuracy_and_speed():
    if not _fake_only():
        return
    win, ctx = _fresh()
    ctx.settings.set("ui_language", "en")
    learn = win.pages["learn"]
    challenge = next(l for l in ctx.content.lessons() if l.id == "L3-06")
    clock, restore = _with_clock()
    try:
        learn.open(challenge)
        text = learn.view.panel.engine.target
        clock.t = 0.0
        _type(learn.view.panel, text[:-1])
        clock.t = 300.0                                                                      # five minutes for ~110 characters: too slow
        _type(learn.view.panel, text[-1])
    finally:
        restore()
    assert challenge.key not in ctx.progress.completed_keys() and "20 words per minute" in learn.view.result.text()
    clock, restore = _with_clock()
    try:
        learn.open(challenge)
        clock.t = 0.0
        _type(learn.view.panel, text[:-1])
        clock.t = 30.0                                                                       # ~44 WPM
        _type(learn.view.panel, text[-1])
    finally:
        restore()
    assert challenge.key in ctx.progress.completed_keys()
    ctx.settings.set("ui_language", "ps")


def test_accuracy_challenge_runs_in_strict_mode():
    if not _fake_only():
        return
    win, ctx = _fresh()
    learn = win.pages["learn"]
    ctx.settings.set("strict_mode", False)
    challenge = next(l for l in ctx.content.lessons() if l.id == "L3-05")
    learn.open(challenge)
    from app.engine.text_normalizer import STRICT
    assert learn.view.panel.engine.rules == STRICT                                            # the lesson overrides the setting
    other = ctx.content.lessons()[0]
    learn.open(other)
    from app.engine.text_normalizer import RELAXED
    assert learn.view.panel.engine.rules == RELAXED
    learn.show_list()


# ---- practice and speed test -------------------------------------------------------------------------
def _choose(combo, data):
    combo.setCurrentIndex(combo.findData(data))


def test_practice_session_is_saved_and_summarised():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["practice"]
    _choose(page.cat, "words")
    _choose(page.dur, 0)
    before = ctx.progress.summary("practice")["sessions"]
    page.start()
    assert page.panel.is_running and page.panel.duration is None
    _type(page.panel, page.panel.engine.target)
    assert ctx.progress.summary("practice")["sessions"] == before + 1 and page.result.text() != ""
    assert "٪" in page.result.text() or "%" in page.result.text()


def test_timed_practice_can_be_finished_early_and_empty_categories_say_so():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["practice"]
    _choose(page.cat, "sentences")
    _choose(page.dur, 60)
    page.start()
    assert page.panel.duration == 60 and page.panel.extender is not None
    _type(page.panel, page.panel.engine.target[:20])
    page.panel.finish()                                                                      # the "Finish" button
    assert not page.panel.is_running and page.result.text() != ""
    _choose(page.cat, "literature")
    page.start()
    assert page.result.text() == _loc(ctx.settings.get("ui_language") == "en" and "en" or "ps")["content.empty"]
    assert not page.panel.is_running


def test_custom_text_needs_text_and_the_message_box_says_so():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["practice"]
    _choose(page.cat, "custom")
    QMessageBox.shown.clear()
    page.custom.setPlainText("   ")
    page.start()
    assert len(QMessageBox.shown) == 1 and not page.panel.is_running
    page.custom.setPlainText("پښتو  ټایپ")
    page.start()
    assert page.panel.is_running and page.panel.engine.target == "پښتو ټایپ"                 # spaces are tidied
    page.panel.stop()


def test_speed_test_saves_results_and_announces_a_personal_best():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["speed_test"]
    page.group.button(60).setChecked(True)
    results = []
    for seconds in (60.0, 20.0):                                                             # the second run is faster
        clock, restore = _with_clock()
        try:
            page.start()
            assert page.panel.duration == 60
            clock.t = 0.0
            _type(page.panel, page.panel.engine.target[:30])
            clock.t = seconds
            page.panel.finish()
        finally:
            restore()
        results.append(page.result_lbl.text())
    in_db = len(ctx.progress.sessions.recent(10, "speed_test"))
    assert page.table.rowCount() == min(10, in_db) and in_db >= 2 and page.table.item(0, 2) is not None and page.table.isVisible() and not page.empty.isVisible()
    assert _loc("ps")["speed.record"] not in results[0] and _loc("ps")["speed.record"] in results[1]
    assert ctx.progress.sessions.recent(1, "speed_test")[0]["session_type"] == "speed_test"


# ---- statistics ----------------------------------------------------------------------------------------
def test_statistics_and_dashboard_reflect_the_sessions_and_the_filter():
    if not _fake_only():
        return
    win, ctx = _fresh()
    stats = win.pages["statistics"]
    res = {"wpm": 25.0, "raw_wpm": 30.0, "accuracy": 90.0, "correct_characters": 90, "incorrect_characters": 10, "total_characters": 100,
           "uncorrected_errors": 0, "duration": 60.0}
    before = {k: ctx.progress.summary(k)["sessions"] for k in (None, "lesson", "practice", "speed_test")}
    for kind in ("practice", "practice", "speed_test", "lesson"):
        ctx.progress.record_session(kind, "pashto", res)
    win.navigate("statistics")
    total = ctx.progress.summary()["sessions"]
    assert total == before[None] + 4 and stats.cards["sessions"].value.text() == _digits(total)
    assert stats.table.rowCount() == min(20, total)
    _choose(stats.filter, "practice")
    assert stats.cards["sessions"].value.text() == _digits(before["practice"] + 2)
    _choose(stats.filter, "speed_test")
    assert stats.table.rowCount() == min(20, before["speed_test"] + 1)
    _choose(stats.filter, "lesson")
    assert stats.table.rowCount() > 0 and all(stats.table.item(r, 1).text() == _loc("ps")["session.lesson"] for r in range(stats.table.rowCount()))
    _choose(stats.filter, "all")
    done, count = len(ctx.progress.completed_keys()), len(ctx.content.lessons())
    win.navigate("dashboard")
    assert win.pages["dashboard"].completed.value.text() == _digits(f"{done} / {count}")
    assert stats.level_rows[1][1].value() == ctx.progress.level_progress(ctx.content.lessons())[1][0] * 100 // 14


def _digits(value):
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if _STATE["ctx"].settings.get("ui_language") == "ps" else str(value)


# ---- settings --------------------------------------------------------------------------------------------
def test_settings_controls_change_settings_and_the_application_follows():
    if not _fake_only():
        return
    win, ctx = _fresh()
    ctrl, app = win.pages["settings"].controls, QApplication.instance()
    _choose(ctrl["theme"], "dark")
    assert ctx.settings.get("theme") == "dark" and "#0E1424" in app.stylesheet
    ctrl["font_size"].setValue(30)
    assert ctx.settings.get("font_size") == 30
    ctrl["font_size"].setValue(30)
    for key in ("show_hands", "show_hint", "show_keyboard", "show_altgr", "strict_mode"):
        ctrl[key].setChecked(not ctx.settings.get(key))
        assert ctx.settings.get(key) is bool(ctrl[key].isChecked())
    ctrl["sound"].setChecked(True)
    assert ctrl["sound_errors"].isEnabled() and ctrl["sound_complete"].isEnabled()
    ctrl["sound"].setChecked(False)
    assert not ctrl["sound_errors"].isEnabled() and not ctrl["sound_complete"].isEnabled()
    panel = win.pages["practice"].panel
    assert panel.keyboard.show_hands is False and panel.keyboard.show_altgr is True and not panel.hint.isVisible()
    _choose(ctrl["ui_language"], "en")
    assert ctx.settings.get("ui_language") == "en" and app.direction == Qt.LeftToRight


def test_reset_asks_first_and_restores_every_default_and_control():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["settings"]
    ctrl = page.controls
    ctx.settings.set("sound", True)
    ctx.settings.set("theme", "dark")
    QMessageBox.answer = QMessageBox.No
    page._confirm_reset()
    assert ctx.settings.get("theme") == "dark" and ctx.settings.get("sound") is True              # "No": nothing changes
    sessions_before = ctx.progress.summary()["sessions"]
    QMessageBox.answer = QMessageBox.Yes
    page._confirm_reset()
    from app.core.constants import DEFAULT_SETTINGS
    assert all(ctx.settings.get(k) == v for k, v in DEFAULT_SETTINGS.items())
    assert ctrl["theme"].currentData() == "light" and ctrl["font_size"].value() == DEFAULT_SETTINGS["font_size"]
    assert ctrl["show_hands"].isChecked() and ctrl["ui_language"].currentData() == "ps" and not ctrl["sound_errors"].isEnabled()
    assert ctx.progress.summary()["sessions"] == sessions_before                                     # progress untouched


# ---- typing details --------------------------------------------------------------------------------------
def test_virtual_keyboard_mirrors_pressed_keys_and_marks_right_and_wrong_presses():
    if not _fake_only():
        return
    win, ctx = _fresh()
    ctx.settings.set("ui_language", "ps")
    learn = win.pages["learn"]
    lesson = next(l for l in ctx.content.lessons() if l.id == "L1-10")                           # Shift letters ښ ټ ڼ
    learn.open(lesson)
    panel = learn.view.panel
    kb = panel.keyboard
    panel.area.keyDown.emit(0x2A)
    assert 0x2A in kb._down
    panel.area.keyUp.emit(0x2A)
    assert 0x2A not in kb._down
    panel.area.keyDown.emit(0x1E); panel.area.keysReleased.emit()
    assert kb._down == set()
    target = panel.engine.expected
    key, state = panel.layout_obj.locate(target)
    assert kb._target is key and kb._state == state and (state != "shift" or _y("شفټ") in panel.hint.text())
    wrong_key = _press_wrong(panel)                                                                 # a wrong key
    assert kb._flash is wrong_key and kb._flash_ok is False
    panel._on_backspace()
    panel._on_key(key.scancode, state == "shift", False, "")
    assert kb._flash is key and kb._flash_ok is True
    panel.stop()
    learn.show_list()


def test_stop_on_error_holds_the_cursor_and_sound_hooks_fire():
    if not _fake_only():
        return
    win, ctx = _fresh()
    played = []
    ctx.sounds._backend = lambda f, ms: played.append((f, ms))
    ctx.sounds._min = 0
    ctx.settings.set("sound", True)
    ctx.settings.set("stop_on_error", True)
    page = win.pages["practice"]
    _choose(page.cat, "words")
    _choose(page.dur, 0)
    page.start()
    engine = page.panel.engine
    assert engine.stop_on_error
    _press_wrong(page.panel)
    assert engine.position == 0 and engine.blocked and played[-1][0] == 420                         # low tone for the mistake
    _type(page.panel, engine.target)
    assert played[-1][0] == 880 and not page.panel.is_running                                       # completion tone
    ctx.settings.set("stop_on_error", False)
    ctx.settings.set("sound", False)
    ctx.settings.reset()


def test_input_modes_physical_keys_versus_windows_layout():
    if not _fake_only():
        return
    win, ctx = _fresh()
    page = win.pages["practice"]
    _choose(page.cat, "words")
    page.start()
    panel = page.panel
    first = panel.engine.expected
    key, state = panel.layout_obj.locate(first)
    panel._on_key(key.scancode, state == "shift", False, "q")                                       # Windows says "q"; physical mode ignores it
    assert panel.engine.position == 1 and panel.engine.correct_chars == 1
    ctx.settings.set("input_mode", "os")
    page.start()
    first = panel.engine.expected                                                                    # a new text: read its first letter again
    key, state = panel.layout_obj.locate(first)
    panel._on_key(key.scancode, state == "shift", False, first)                                     # Windows layout mode uses the text
    assert panel.engine.position == 1 and panel.engine.correct_chars == 1
    panel._on_key(key.scancode, False, False, "")                                                   # no text: nothing happens
    assert panel.engine.position == 1
    ctx.settings.set("input_mode", "physical")
    panel.stop()


# ---- start-up of the real entry point and recovery -------------------------------------------------
def test_main_entry_point_starts_and_creates_database_and_backup():
    if not _fake_only():
        return
    import importlib
    from datetime import date
    old = os.environ.get("APPDATA")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["APPDATA"] = tmp
        try:
            main = importlib.import_module("main")
            main.main()
            data = pathlib.Path(tmp) / "PashtoType"
            assert (data / "pashtotype.db").exists() and (data / "backups" / f"pashtotype-{date.today():%Y%m%d}.db").exists()
        finally:
            if old is None:
                os.environ.pop("APPDATA")
            else:
                os.environ["APPDATA"] = old
    assert "showMaximized()" in (ROOT / "main.py").read_text(encoding="utf-8")                      # opens on the whole screen


def test_a_damaged_progress_file_is_replaced_and_the_user_is_told_once():
    if not _fake_only():
        return
    from app.i18n.translator import translator
    from app.services.context import build_context
    from app.ui.main_window import MainWindow
    from PySide6.QtCore import QTimer
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "pashtotype.db").write_bytes(b"not a database" * 40)
    ctx = build_context(folder / "pashtotype.db")
    QMessageBox.shown.clear()
    QTimer.pending.clear()
    MainWindow(ctx)
    QTimer.run_pending()
    assert len(QMessageBox.shown) == 1 and ctx.recovered_from in QMessageBox.shown[0][1]
    assert QMessageBox.shown[0][0] == translator.tr("db.recovered_title")
    translator.set_language("ps")
