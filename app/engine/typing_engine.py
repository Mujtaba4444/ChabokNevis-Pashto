"""Real-time comparison of typed input against a target text (UI independent)."""
from __future__ import annotations

from enum import Enum

from .statistics_engine import accuracy, wpm
from .text_normalizer import RELAXED, NormalizationRules, canonical_text, chars_match, compose_typed


class CharState(Enum):
    PENDING = 0
    CORRECT = 1
    INCORRECT = 2
    CURRENT = 3


class TypingEngine:
    """Walks through `target` one character at a time.

    * The target is stored in canonical form (see text_normalizer) and that is what must be displayed.
    * A mistake advances the cursor (red) and Backspace can remove it.
    * Composition: typing a base letter and then its mark (ا then U+0654) is accepted for a precomposed target letter (أ);
      the base keystroke that was marked wrong becomes correct. Backspace undoes the composition first."""

    def __init__(self, target: str, rules: NormalizationRules = RELAXED, stop_on_error: bool = False):
        self.rules = rules
        self.stop_on_error = stop_on_error     # a wrong key is counted but does not advance the cursor
        self._stuck: str | None = None          # the wrong key being held at the cursor (stop-on-error mode)
        self.target = canonical_text(target, rules)
        self._ok: list[bool] = []
        self._typed: list[str] = []
        self._events: list[tuple] = []      # ("c",) = a character at a new position, ("m", previous char) = a composition
        self.keystrokes = 0
        self.correct_keystrokes = 0
        self.incorrect_keystrokes = 0

    # ---- state ------------------------------------------------------------------
    @property
    def position(self) -> int:
        return len(self._ok)

    @property
    def finished(self) -> bool:
        return self.position >= len(self.target)

    @property
    def expected(self) -> str | None:
        return None if self.finished else self.target[self.position]

    @property
    def blocked(self) -> bool:
        """Stop-on-error mode: a wrong key was pressed and the right one is still needed."""
        return self._stuck is not None

    @property
    def remaining(self) -> int:
        return max(0, len(self.target) - self.position)

    @property
    def correct_chars(self) -> int:
        """Characters that are correct in the text as it currently stands."""
        return sum(self._ok)

    @property
    def uncorrected_errors(self) -> int:
        """Wrong characters still in the text (mistakes the learner has not fixed)."""
        return len(self._ok) - sum(self._ok)

    # ---- input ------------------------------------------------------------------
    def type_char(self, ch: str) -> bool | None:
        """Register a typed character. Returns True/False, or None if already finished."""
        if self.finished:
            return None
        if self.stop_on_error:
            return self._type_stopping(ch)
        if self._ok and not self._ok[-1]:                       # can this mark complete the previous (wrong) letter?
            composed = compose_typed(self._typed[-1], ch)
            if composed and chars_match(self.target[self.position - 1], composed, self.rules):
                self._events.append(("m", self._typed[-1]))
                self._typed[-1], self._ok[-1] = composed, True
                self.keystrokes += 1
                self.incorrect_keystrokes -= 1                  # the base keystroke was right after all ...
                self.correct_keystrokes += 2                    # ... and so is the mark
                return True
        ok = chars_match(self.target[self.position], ch, self.rules)
        self._ok.append(ok)
        self._typed.append(ch)
        self._events.append(("c",))
        self.keystrokes += 1
        if ok:
            self.correct_keystrokes += 1
        else:
            self.incorrect_keystrokes += 1
        return ok

    def _type_stopping(self, ch: str) -> bool:
        expected = self.target[self.position]
        if self._stuck is not None:                              # a base letter was wrong: does this mark complete the right letter?
            composed = compose_typed(self._stuck, ch)
            if composed and chars_match(expected, composed, self.rules):
                self._stuck = None
                self._ok.append(True)
                self._typed.append(composed)
                self._events.append(("c",))
                self.keystrokes += 1
                self.incorrect_keystrokes -= 1                   # the base keystroke was right after all
                self.correct_keystrokes += 2
                return True
        self.keystrokes += 1
        if chars_match(expected, ch, self.rules):
            self._stuck = None
            self._ok.append(True)
            self._typed.append(ch)
            self._events.append(("c",))
            self.correct_keystrokes += 1
            return True
        self._stuck = ch                                         # wrong: counted, cursor stays
        self.incorrect_keystrokes += 1
        return False

    def backspace(self) -> bool:
        if self._stuck is not None:                              # drop the wrong key being held
            self._stuck = None
            return True
        if not self._events:
            return False
        event = self._events.pop()
        if event[0] == "m":                                     # undo a composition: back to the wrong base letter
            self._typed[-1], self._ok[-1] = event[1], False
        else:
            self._ok.pop()
            self._typed.pop()
        return True

    def extend(self, more: str) -> None:
        self.target += canonical_text(more, self.rules)

    def states(self) -> list[CharState]:
        out = [CharState.CORRECT if ok else CharState.INCORRECT for ok in self._ok]
        if not self.finished:
            out.append(CharState.CURRENT)
        out.extend([CharState.PENDING] * (len(self.target) - len(out)))
        return out

    def result(self, seconds: float) -> dict:
        """Accuracy uses keystrokes (so corrected mistakes still count);
        WPM uses the correct characters left in the final text (net speed); raw WPM counts every keystroke.
        A 'word' is 5 characters, the usual convention."""
        return {
            "wpm": wpm(self.correct_chars, seconds),                # net: correct characters left in the text
            "raw_wpm": wpm(self.keystrokes, seconds),               # gross: every keystroke counted
            "accuracy": accuracy(self.correct_keystrokes, self.keystrokes),
            "correct_characters": self.correct_keystrokes,
            "incorrect_characters": self.incorrect_keystrokes,
            "total_characters": self.keystrokes,
            "uncorrected_errors": self.uncorrected_errors,
            "remaining": self.remaining,
            "duration": seconds,
        }
