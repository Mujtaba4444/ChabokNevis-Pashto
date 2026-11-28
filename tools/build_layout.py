"""Builds content/layouts/pashto_afghanistan.json from the published KBDPASH table + the physical key positions.

    python tools/build_layout.py          # rewrite the layout file
    python tools/build_layout.py --check  # exit 1 if the file on disk differs (used by the tests)

Scancodes are the standard PC set-1 make codes of an ANSI keyboard; rows/cols describe where the key is drawn."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "content/layouts/sources/kbdpash_published.json"
OUT = ROOT / "content/layouts/pashto_afghanistan.json"

# (latin legend, virtual key, scancode, row, col)
PHYSICAL = (
    [("`", "VK_OEM_3", 0x29, 0, 0)] + [(str(d % 10), f"VK_{d % 10}", 0x01 + d, 0, d) for d in range(1, 11)]
    + [("-", "VK_OEM_MINUS", 0x0C, 0, 11), ("=", "VK_OEM_PLUS", 0x0D, 0, 12)]
    + [(c.lower(), f"VK_{c}", sc, 1, i) for i, (c, sc) in enumerate(zip("QWERTYUIOP", range(0x10, 0x1A)))]
    + [("[", "VK_OEM_4", 0x1A, 1, 10), ("]", "VK_OEM_6", 0x1B, 1, 11), ("\\", "VK_OEM_5", 0x2B, 1, 12)]
    + [(c.lower(), f"VK_{c}", sc, 2, i) for i, (c, sc) in enumerate(zip("ASDFGHJKL", range(0x1E, 0x27)))]
    + [(";", "VK_OEM_1", 0x27, 2, 9), ("'", "VK_OEM_7", 0x28, 2, 10)]
    + [(c.lower(), f"VK_{c}", sc, 3, i) for i, (c, sc) in enumerate(zip("ZXCVBNM", range(0x2C, 0x33)))]
    + [(",", "VK_OEM_COMMA", 0x33, 3, 7), (".", "VK_OEM_PERIOD", 0x34, 3, 8), ("/", "VK_OEM_2", 0x35, 3, 9)]
)


def _chars(codes):
    return ["".join(chr(int(c, 16)) for c in [x]) if x else "" for x in codes]


def build() -> dict:
    table = json.loads(SRC.read_text(encoding="utf-8"))["keys"]
    keys = []
    for latin, vk, sc, row, col in PHYSICAL:
        base, shift, altgr = _chars(table[vk])
        keys.append({"latin": latin, "vk": vk, "scancode": sc, "row": row, "col": col, "base": base, "shift": shift, "altgr": altgr})
    sb, ss, sa = _chars(table["VK_SPACE"])
    return {"schema": 2, "id": "pashto_afghanistan", "name": "Pashto (Afghanistan) - Windows standard",
            "windows_klid": "00000463", "source": "content/layouts/sources/kbdpash_published.json",
            "space": {"scancode": 0x39, "base": sb, "shift": ss, "altgr": sa}, "keys": keys}


def render() -> str:
    return json.dumps(build(), indent=1, ensure_ascii=True) + "\n"


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if OUT.exists() and OUT.read_text(encoding="utf-8") == render() else 1)
    OUT.write_text(render(), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT), "-", len(build()["keys"]), "keys")
