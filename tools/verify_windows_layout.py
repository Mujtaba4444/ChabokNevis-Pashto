"""Checks content/layouts/pashto_afghanistan.json against the real Windows keyboard layout.

Run this on Windows (any Python 3.9+, no extra packages):

    python tools/verify_windows_layout.py                 # load the Pashto (Afghanistan) layout from Windows and compare
    python tools/verify_windows_layout.py --dump os.json  # also save what Windows returned
    python tools/verify_windows_layout.py --load os.json  # compare a saved dump (works on any system)

It asks Windows (ToUnicodeEx) what every physical key types in the base, Shift and AltGr states.
Exit code 0 = identical, 1 = differences found, 2 = could not query Windows."""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.layout_check import compare  # noqa: E402
from app.core.layouts import load_layouts  # noqa: E402

LAYOUT_ID = "pashto_afghanistan"


def dump_from_windows(klid: str, layout) -> dict:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.LoadKeyboardLayoutW.argtypes = [wintypes.LPCWSTR, wintypes.UINT]
    user32.LoadKeyboardLayoutW.restype = wintypes.HKL
    user32.MapVirtualKeyExW.argtypes = [wintypes.UINT, wintypes.UINT, wintypes.HKL]
    user32.MapVirtualKeyExW.restype = wintypes.UINT
    user32.ToUnicodeEx.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_ubyte), wintypes.LPWSTR,
                                   ctypes.c_int, wintypes.UINT, wintypes.HKL]
    user32.ToUnicodeEx.restype = ctypes.c_int

    hkl = user32.LoadKeyboardLayoutW(klid, 0x80)          # KLF_NOTELLSHELL: load without switching the user's layout
    if not hkl:
        raise OSError(f"Windows could not load keyboard layout {klid} (is 'Pashto (Afghanistan)' installed?)")
    langid = ctypes.cast(hkl, ctypes.c_void_p).value & 0xFFFF
    print(f"Loaded layout {klid}: language id 0x{langid:04X} (Pashto/Afghanistan is 0x0463)")
    MAPVK_VSC_TO_VK_EX = 3

    def typed(vk, sc, state):
        keys = (ctypes.c_ubyte * 256)()
        if state == "shift":
            keys[0x10] = 0x80
        elif state == "altgr":
            keys[0x11] = 0x80                              # AltGr = Ctrl + Alt
            keys[0x12] = 0x80
        buf = ctypes.create_unicode_buffer(8)
        n = user32.ToUnicodeEx(vk, sc, keys, buf, 8, 0x4, hkl)   # flag 4: do not change the keyboard state
        if n < 0:                                          # dead key: flush it so it cannot affect the next call
            user32.ToUnicodeEx(0x20, 0x39, (ctypes.c_ubyte * 256)(), buf, 8, 0x4, hkl)
            return "<dead key>"
        return buf.value[:n] if n > 0 else ""

    out = {}
    scancodes = [k.scancode for k in layout.keys] + [layout.space["scancode"]]
    for sc in scancodes:
        vk = user32.MapVirtualKeyExW(sc, MAPVK_VSC_TO_VK_EX, hkl)
        out[str(sc)] = {s: typed(vk, sc, s) for s in ("base", "shift", "altgr")}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--klid", default="00000463", help="Windows keyboard layout id (default 00000463 = Pashto (Afghanistan))")
    ap.add_argument("--dump", help="save the dump taken from Windows to this file")
    ap.add_argument("--load", help="compare this saved dump instead of asking Windows")
    args = ap.parse_args()
    layout = load_layouts()[LAYOUT_ID]
    if args.load:
        os_dump = json.loads(pathlib.Path(args.load).read_text(encoding="utf-8"))
    else:
        if sys.platform != "win32":
            print("This check must run on Windows (or use --load with a dump made on Windows).")
            return 2
        try:
            os_dump = dump_from_windows(args.klid, layout)
        except OSError as e:
            print("ERROR:", e)
            return 2
        if args.dump:
            pathlib.Path(args.dump).write_text(json.dumps(os_dump, ensure_ascii=True, indent=1), encoding="utf-8")
    problems = compare(os_dump, layout)
    if problems:
        print(f"{len(problems)} difference(s) between the layout file and Windows:")
        print("\n".join("  " + p for p in problems))
        return 1
    print(f"OK: all {len(layout.keys) + 1} keys x 3 states match Windows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
