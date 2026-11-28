from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass

from ..core.config import content_path
from ..core.constants import CONTENT_ID, LESSON_PASS_ACCURACY

# letters used by the "individual characters" practice (every letter typeable on the Pashto layout, Pashto-specific ones included)
ALPHABET = "ابپتټثجچحخدډذرړزژږسشښصضطظعغفقکګلمنڼوهیيېۍئؤځڅ"


@dataclass
class Lesson:
    key: str
    id: str
    level: int
    title: str
    intro: str
    variant: str = CONTENT_ID
    difficulty: int = 1
    text: str = ""
    drill: str = ""
    length: int = 80
    status: str = "draft"     # "draft" until a native Pashto speaker has reviewed it
    new: str = ""             # letters first introduced by this lesson (checked by the content linter)
    strict: bool = False      # exact letters (no look-alike matching) for this lesson
    pass_accuracy: float = LESSON_PASS_ACCURACY
    target_wpm: float = 0.0   # 0 = no speed requirement


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


class ContentService:
    """Lessons and practice texts of PashtoType (a single content set: content/pashto/)."""

    def __init__(self, settings, root=None):
        self.settings = settings
        self._root = root                 # content folder override (tests); default is content/pashto/
        self._rng = random.Random()
        self._lessons: list[Lesson] | None = None
        self._pool: dict | None = None

    def _file(self, name: str):
        return (self._root or content_path(CONTENT_ID)) / name

    @property
    def variant(self) -> str:         # stored as the `language` of every session
        return CONTENT_ID

    def lessons(self) -> list[Lesson]:
        if self._lessons is None:
            items = _read(self._file("lessons.json")) or []
            out = [Lesson(key=f"{CONTENT_ID}/{d['id']}", id=d["id"], level=d["level"], title=d["title"],
                          intro=d.get("intro", ""), difficulty=d.get("difficulty", d["level"]), text=d.get("text", ""),
                          drill=d.get("drill", ""), length=d.get("length", 80), status=d.get("status", "draft"), new=d.get("new", ""),
                          strict=bool(d.get("strict", False)), pass_accuracy=float(d.get("pass_accuracy", LESSON_PASS_ACCURACY)),
                          target_wpm=float(d.get("target_wpm", 0))) for d in items]
            out.sort(key=lambda l: l.id)
            self._lessons = out
        return self._lessons

    def lesson_text(self, lesson: Lesson) -> str:
        return lesson.text or self.drill(lesson.drill, lesson.length)

    def drill(self, chars: str, length: int, max_group: int = 4) -> str:
        letters = [c for c in chars if not c.isspace()]
        if not letters:
            return ""
        out, n = [], 0
        while n < length:
            g = "".join(self._rng.choice(letters) for _ in range(self._rng.randint(2, max_group)))
            n += len(g) + (1 if out else 0)             # n is the exact length of " ".join(out)
            out.append(g)
        return " ".join(out)

    def pool(self, category: str) -> list[str]:
        if self._pool is None:
            self._pool = _read(self._file("pool.json")) or {}
        return self._pool.get(category, [])

    def practice_text(self, category: str, difficulty: int = 1, min_chars: int = 200) -> str:
        """Text for free practice / speed tests; returns "" when no content exists yet."""
        if category == "characters":
            return self.drill(ALPHABET, min_chars, 2 + difficulty)
        items = sorted(set(self.pool(category)), key=len)     # an empty category stays empty (no silent substitution)
        if not items:
            return ""
        frac = {1: 0.4, 2: 0.7}.get(difficulty, 1.0)
        items = items[:max(3, math.ceil(len(items) * frac))]
        out, n, order = [], 0, []
        while n < min_chars:
            if not order:
                order = items[:]
                self._rng.shuffle(order)
            s = order.pop()
            n += len(s) + (1 if out else 0)             # n is the exact length of " ".join(out), so len(text) >= min_chars
            out.append(s)
        return " ".join(out)
