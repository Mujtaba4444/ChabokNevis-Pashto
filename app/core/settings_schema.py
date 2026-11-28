"""What each setting may contain. Values read from the database are cleaned against this, so a damaged or hand-edited
value (wrong type, out of range, unknown choice) can never break the application."""
from __future__ import annotations

from .constants import DEFAULT_SETTINGS

SPECS: dict[str, dict] = {
    "ui_language": {"type": "str"},
    "theme": {"type": "choice", "choices": ("light", "dark")},
    "font_family": {"type": "str"},                          # "" = automatic
    "font_size": {"type": "int", "min": 12, "max": 48},
    "daily_goal_minutes": {"type": "int", "min": 1, "max": 240},
    "keyboard_layout": {"type": "str"},
    "input_mode": {"type": "choice", "choices": ("physical", "os")},
    "show_keyboard": {"type": "bool"}, "show_altgr": {"type": "bool"}, "show_hands": {"type": "bool"}, "show_hint": {"type": "bool"},
    "strict_mode": {"type": "bool"}, "stop_on_error": {"type": "bool"},
    "sound": {"type": "bool"}, "sound_errors": {"type": "bool"}, "sound_complete": {"type": "bool"},
    "sound_volume": {"type": "int", "min": 0, "max": 100},
    "sound_index": {"type": "int", "min": 0, "max": 5},
}
assert set(SPECS) == set(DEFAULT_SETTINGS), "every setting needs a spec"


def sanitize(key: str, value):
    """The cleaned value, or the default when `value` is not acceptable for `key`."""
    spec, default = SPECS[key], DEFAULT_SETTINGS[key]
    kind = spec["type"]
    if kind == "bool":
        return value if isinstance(value, bool) else default
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return default
        return max(spec["min"], min(spec["max"], int(value)))       # out-of-range numbers are clamped
    if kind == "choice":
        return value if value in spec["choices"] else default
    return value.strip()[:100] if isinstance(value, str) else default
