"""Sound feedback. Respects the sound settings; the actual tone is produced by a replaceable backend (testable)."""
from __future__ import annotations

import sys
import threading
import time

TONES = {"error": (420, 70), "complete": (880, 160)}     # (frequency Hz, milliseconds)


def _beep(winsound, frequency: int, milliseconds: int) -> None:
    try:
        winsound.Beep(frequency, milliseconds)
    except RuntimeError:                  # Windows refuses overlapping beeps: skipping one tone is harmless
        pass


def default_backend(frequency: int, milliseconds: int) -> None:
    """A real tone through winsound on Windows (in a thread, so typing is never blocked); the system beep elsewhere."""
    try:
        import winsound
        threading.Thread(target=_beep, args=(winsound, frequency, milliseconds), daemon=True).start()
    except ImportError:
        try:
            from PySide6.QtWidgets import QApplication
            QApplication.beep()
        except Exception:
            sys.stdout.write("\a")


class SoundPlayer:
    def __init__(self, get_setting, backend=default_backend, clock=time.monotonic, min_interval: float = 0.08):
        self._get, self._backend, self._clock, self._min = get_setting, backend, clock, min_interval
        self._last = {}

    def play(self, kind: str) -> bool:
        """Play the tone for 'error' or 'complete' if the settings allow it. Returns True if a tone was started."""
        if not self._get("sound"):
            return False
        if kind == "error" and not self._get("sound_errors"):
            return False
        if kind == "complete" and not self._get("sound_complete"):
            return False
        now = self._clock()
        if now - self._last.get(kind, -1e9) < self._min:           # fast typing must not pile up tones
            return False
        self._last[kind] = now
        frequency, milliseconds = TONES[kind]
        self._backend(frequency, milliseconds)
        return True
