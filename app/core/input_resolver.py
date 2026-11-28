"""Decides which character a key press means (no Qt, so it can be tested)."""
from __future__ import annotations

INPUT_PHYSICAL = "physical"   # the physical key (scancode) is looked up in our verified layout, whatever Windows has active
INPUT_OS = "os"               # trust the character produced by the Windows keyboard layout


def resolve_char(layout, mode: str, scancode: int, shift: bool, altgr: bool, text: str, expected: str | None = None) -> str | None:
    """`expected` is the character the learner has to type next. For mixed Pashto/English text, an expected Latin letter
    is typed with an English keyboard layout active in Windows, so the Windows character is used for it."""
    if mode == INPUT_PHYSICAL and expected and expected.isascii() and expected.isalpha() and text and text.isascii():
        return text
    if mode == INPUT_PHYSICAL and scancode:
        ch = layout.char_for(scancode, shift, altgr)
        if ch:
            return ch
        if layout.key_by_scancode(scancode) or scancode == layout.space["scancode"]:
            return None          # a layout key that has no character in this Shift/AltGr state: ignore it
    return text or None          # unmapped keys (e.g. the numeric keypad) and OS mode use the OS character
