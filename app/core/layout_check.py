"""Compares our layout with a dump taken from the operating system (see tools/verify_windows_layout.py)."""
from __future__ import annotations

from .layouts import STATES, Layout


def _u(text: str) -> str:
    return " ".join(f"U+{ord(c):04X}" for c in text) or "(none)"


def compare(os_dump: dict, layout: Layout) -> list[str]:
    """os_dump: {"<scancode>": {"base": str, "shift": str, "altgr": str}}. Returns human-readable mismatches."""
    problems = []
    entries = [(k.latin.upper(), k.scancode, {s: k.char(s) for s in STATES}) for k in layout.keys]
    entries.append(("SPACE", layout.space["scancode"], {s: layout.space[s] for s in STATES}))
    for name, sc, expected in entries:
        got = os_dump.get(str(sc))
        if got is None:
            problems.append(f"{name} (scancode 0x{sc:02X}): missing from the OS dump")
            continue
        for state in STATES:
            if got.get(state, "") != expected[state]:
                problems.append(f"{name} (scancode 0x{sc:02X}) {state}: layout has {_u(expected[state])}, OS gives {_u(got.get(state, ''))}")
    return problems
