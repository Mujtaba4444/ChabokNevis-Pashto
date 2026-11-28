"""Stage 3: the Pashto (Afghanistan) Windows layout, physical-key input, verification tool."""
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from app.core.input_resolver import INPUT_OS, INPUT_PHYSICAL, resolve_char  # noqa: E402
from app.core.layout_check import compare  # noqa: E402
from app.core.layouts import FINGER_OF, load_layouts  # noqa: E402

LAYOUT = load_layouts()["pashto_afghanistan"]
SC = {k.latin: k.scancode for k in LAYOUT.keys}


def test_layout_file_is_exactly_what_the_published_table_produces():
    import build_layout
    assert (ROOT / "content/layouts/pashto_afghanistan.json").read_text(encoding="utf-8") == build_layout.render()


def test_source_table_and_physical_keys_cover_each_other():
    import build_layout
    table = json.loads(build_layout.SRC.read_text(encoding="utf-8"))["keys"]
    assert {vk for _, vk, *_ in build_layout.PHYSICAL} == set(table) - {"VK_SPACE"}


def test_geometry_of_the_ansi_main_block():
    rows = {}
    for k in LAYOUT.keys:
        rows.setdefault(k.row, []).append(k.col)
    assert {r: len(c) for r, c in rows.items()} == {0: 13, 1: 13, 2: 11, 3: 10}
    assert all(sorted(c) == list(range(len(c))) for c in rows.values())
    assert len({k.scancode for k in LAYOUT.keys}) == 47 and all(k.base for k in LAYOUT.keys) and all(k.latin in FINGER_OF for k in LAYOUT.keys)


def test_the_twelve_pashto_letters_are_where_windows_puts_them():
    expected = {"ټ": ("j", "shift"), "ډ": ("n", "shift"), "ړ": ("m", "base"), "ږ": (".", "base"), "ښ": ("a", "shift"),
                "ګ": ("'", "base"), "ڼ": ("k", "shift"), "څ": ("p", "shift"), "ځ": ("o", "shift"), "ۍ": ("s", "shift"),
                "ئ": ("z", "base"), "ؤ": ("m", "shift")}
    for ch, (latin, state) in expected.items():
        key, got = LAYOUT.locate(ch)
        assert (key.latin, got) == (latin, state), ch
    assert sum(1 for v in expected.values() if v[1] == "shift") == 8          # eight of the twelve need Shift


def test_digits_punctuation_and_special_characters():
    assert [LAYOUT.char_for(SC[d]) for d in "1234567890"] == list("۱۲۳۴۵۶۷۸۹۰")
    assert LAYOUT.char_for(SC["/"], shift=True) == "؟" and LAYOUT.char_for(SC[","], shift=True) == "،" and LAYOUT.char_for(SC["'"], shift=True) == "؛"
    assert LAYOUT.char_for(SC["b"], shift=True) == "\u200c" and LAYOUT.char_for(SC["`"]) == "\u200d"      # ZWNJ, ZWJ
    assert LAYOUT.char_for(SC["["], shift=True) == "]" and LAYOUT.char_for(SC["]"], shift=True) == "["      # mirrored brackets
    assert LAYOUT.char_for(SC["4"], shift=True) == "؋"                                                        # Afghani sign


def test_char_for_states_space_and_unmapped_keys():
    assert LAYOUT.char_for(SC["d"]) == "ی" and LAYOUT.char_for(SC["d"], shift=True) == "ي" and LAYOUT.char_for(SC["d"], altgr=True) == "ے"
    assert LAYOUT.char_for(SC["a"], altgr=True) is None                  # no AltGr character on this key
    assert LAYOUT.char_for(0x39) == " " and LAYOUT.char_for(0x39, altgr=True) == "\u00a0"
    assert LAYOUT.char_for(0x7F) is None                                 # unknown scancode


def test_locate_prefers_exact_characters_then_look_alikes():
    k, s = LAYOUT.locate("ي"); assert (k.latin, s) == ("d", "shift")     # Arabic yeh: Shift+D
    k, s = LAYOUT.locate("ی"); assert (k.latin, s) == ("d", "base")      # Farsi yeh: plain D
    k, s = LAYOUT.locate("."); assert (k.latin, s) == (".", "shift")
    k, s = LAYOUT.locate("ے"); assert (k.latin, s) == ("d", "altgr")
    assert LAYOUT.locate("٣") is not None                                 # Arabic-Indic digit matches the Persian-style digit key
    assert LAYOUT.locate(" ") is None and LAYOUT.locate("Z") is None


def test_input_resolver_physical_mode_ignores_the_os_layout():
    a, d = SC["a"], SC["d"]
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, a, False, False, "a") == "ش"        # English layout is active in Windows
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, SC["j"], True, False, "J") == "ټ"
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, d, False, True, "") == "ے"
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, 0x39, False, False, " ") == " "
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, a, False, True, "") is None          # mapped key, nothing in that state: ignored
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, 0x4F, False, False, "1") == "1"       # unmapped key (numpad): OS character
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, 0, False, False, "x") == "x"          # no scancode available: OS character


def test_input_resolver_os_mode_trusts_windows():
    assert resolve_char(LAYOUT, INPUT_OS, SC["a"], False, False, "ش") == "ش"
    assert resolve_char(LAYOUT, INPUT_OS, SC["a"], False, False, "") is None


def _dump_of(layout):
    d = {str(k.scancode): {"base": k.base, "shift": k.shift, "altgr": k.altgr} for k in layout.keys}
    d[str(layout.space["scancode"])] = {s: layout.space[s] for s in ("base", "shift", "altgr")}
    return d


def test_layout_check_accepts_identical_and_reports_every_difference():
    dump = _dump_of(LAYOUT)
    assert compare(dump, LAYOUT) == []
    dump[str(SC["j"])]["shift"] = "ٹ"                      # Urdu letter instead of ټ
    del dump[str(SC["q"])]
    problems = compare(dump, LAYOUT)
    assert len(problems) == 2 and any("J" in p and "U+067C" in p and "U+0679" in p for p in problems) and any("missing" in p for p in problems)


def _run_tool(*args):
    return subprocess.run([sys.executable, str(ROOT / "tools/verify_windows_layout.py"), *args], capture_output=True, text=True)


def test_verification_tool_command_line_with_saved_dumps():
    with tempfile.TemporaryDirectory() as tmp:
        good, bad = pathlib.Path(tmp) / "good.json", pathlib.Path(tmp) / "bad.json"
        good.write_text(json.dumps(_dump_of(LAYOUT)), encoding="utf-8")
        d = _dump_of(LAYOUT); d[str(SC["k"])]["base"] = "x"
        bad.write_text(json.dumps(d), encoding="utf-8")
        ok, ko = _run_tool("--load", str(good)), _run_tool("--load", str(bad))
        assert ok.returncode == 0 and "OK" in ok.stdout
        assert ko.returncode == 1 and "scancode 0x25" in ko.stdout
        if sys.platform != "win32":
            assert _run_tool().returncode == 2                # asking Windows is only possible on Windows


def test_expected_latin_letters_use_the_windows_character_for_mixed_text():
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, SC["w"], False, False, "w", expected="w") == "w"
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, SC["w"], True, False, "W", expected="W") == "W"
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, SC["w"], False, False, "w", expected="ب") == "ص"     # Pashto expected: physical key
    assert resolve_char(LAYOUT, INPUT_PHYSICAL, SC["w"], False, False, "ص", expected="w") == "ص"      # no ASCII text: layout char


def test_locate_latin_highlights_the_physical_key_for_english_characters():
    k, s = LAYOUT.locate_latin("w"); assert (k.latin, s) == ("w", "base")
    k, s = LAYOUT.locate_latin("W"); assert (k.latin, s) == ("w", "shift")
    k, s = LAYOUT.locate_latin("?"); assert (k.latin, s) == ("/", "shift")
    assert LAYOUT.locate_latin("€") is None
