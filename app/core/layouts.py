"""Physical keyboard layouts (content/layouts/*.json, built from the published Windows tables).

A key is identified by its scancode (its physical position), and produces one character per state:
base, shift (Shift) or altgr (AltGr = right Alt = Ctrl+Alt on Windows)."""
from __future__ import annotations

import json
from dataclasses import dataclass

from ..engine.text_normalizer import normalize_char
from .config import content_path

SPACE_SCANCODE = 0x39
STATES = ("base", "shift", "altgr")

_US_BASE = "`1234567890-=[]\\;',./"
_US_SHIFT = '~!@#$%^&*()_+{}|:"<>?'
_SHIFT_OF = dict(zip(_US_BASE, _US_SHIFT))

_FINGER_KEYS = {
    "L5": "`1qaz", "L4": "2wsx", "L3": "3edc", "L2": "45rtfgvb",
    "R2": "67yuhjnm", "R3": "8ik,", "R4": "9ol.", "R5": "0-=p[]\\;'/",
}
FINGER_OF = {k: f for f, keys in _FINGER_KEYS.items() for k in keys}


@dataclass(frozen=True)
class Key:
    latin: str        # legend of the physical (US) key
    vk: str
    scancode: int
    row: int
    col: int
    finger: str
    base: str
    shift: str
    altgr: str
    shift_latin: str

    def char(self, state: str) -> str:
        return {"base": self.base, "shift": self.shift, "altgr": self.altgr}[state]


class Layout:
    def __init__(self, layout_id: str, name: str, keys=(), space: dict | None = None, meta: dict | None = None):
        self.id, self.name, self.meta = layout_id, name, meta or {}
        self.space = space or {"scancode": SPACE_SCANCODE, "base": " ", "shift": " ", "altgr": "\u00a0"}
        self.keys: list[Key] = []
        self._by_scancode: dict[int, Key] = {}
        for d in keys:
            latin = d["latin"]
            sl = latin.upper() if latin.isalpha() else _SHIFT_OF.get(latin, "")
            k = Key(latin, d.get("vk", ""), d["scancode"], d["row"], d["col"], FINGER_OF.get(latin, "R5"),
                    d.get("base", ""), d.get("shift", ""), d.get("altgr", ""), sl)
            self.keys.append(k)
            self._by_scancode[k.scancode] = k
        self._exact: dict[str, tuple[Key, str]] = {}
        self._norm: dict[str, tuple[Key, str]] = {}
        for state in STATES:                    # base wins over shift, shift over altgr, when a character repeats
            for k in self.keys:
                ch = k.char(state)
                if ch:
                    self._exact.setdefault(ch, (k, state))
                    self._norm.setdefault(normalize_char(ch), (k, state))

    def key_by_scancode(self, scancode: int) -> Key | None:
        return self._by_scancode.get(scancode)

    def char_for(self, scancode: int, shift: bool = False, altgr: bool = False) -> str | None:
        """The character the physical key `scancode` types in this layout (None if nothing is assigned)."""
        state = "altgr" if altgr else "shift" if shift else "base"
        if scancode == self.space["scancode"]:
            return self.space[state] or None
        k = self._by_scancode.get(scancode)
        return (k.char(state) or None) if k else None

    def locate(self, ch: str) -> tuple[Key, str] | None:
        """(key, state) that types `ch`. An exact match wins (so ي needs Shift+D, ی is the plain D key);
        otherwise look-alike characters are matched after normalization. The space bar is not a Key."""
        return self._exact.get(ch) or self._norm.get(normalize_char(ch))


def _locate_latin(self, ch: str):
    """(key, state) of the physical key that types the Latin/ASCII character `ch` on an English layout (for mixed text)."""
    for k in self.keys:
        if ch == k.latin:
            return k, "base"
        if ch == k.shift_latin:
            return k, "shift"
    return None


Layout.locate_latin = _locate_latin


def load_layouts() -> dict[str, Layout]:
    layouts: dict[str, Layout] = {}
    folder = content_path("layouts")
    for path in sorted(folder.glob("*.json")) if folder.exists() else []:
        data = json.loads(path.read_text(encoding="utf-8"))
        layouts[data["id"]] = Layout(data["id"], data["name"], data["keys"], data.get("space"), data)
    return layouts
