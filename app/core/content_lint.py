"""Content linter (no Qt): checks lessons and practice texts before they can reach a learner.

Errors block a release; warnings are for the content reviewer. Run it with  python tools/lint_content.py
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..engine.text_normalizer import canonical_text

PASHTO_SPECIFIC = "ټډړږښګڼڅځۍېئؤ"
# letters that belong to Persian / Arabic / Urdu only; they must never appear in Pashto lesson text
FORBIDDEN_LETTERS = "گڈٹڑںےہھۃكىۓ"
LATIN_OR_DIGIT = re.compile(r"[A-Za-z0-9\u0660-\u0669]")
LESSON_ID = re.compile(r"^L([1-4])-(\d{2})$")
POOL_LIMITS = {
    "words": (1, 20),
    "sentences": (8, 140),
    "paragraphs": (60, 400),
    "conversation": (3, 80),
    "educational": (8, 140),
    "literature": (8, 400),
}
LEVELS = (1, 2, 3, 4)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def _letters(text: str) -> set[str]:
    return {c for c in text if "\u0600" <= c <= "\u06ff" and c.isalpha()}


def untypeable(text: str, layout) -> list[str]:
    """Characters of `text` that no key of the layout produces (the space bar is fine)."""
    return sorted({c for c in text if c != " " and layout.locate(c) is None})


def check_text(label: str, text: str, layout, report: Report):
    if canonical_text(text) != text:
        report.errors.append(
            f"{label}: not in canonical Unicode form (decomposed marks, U+06C0 or invisible marks): re-save it as typed on the layout"
        )
    bad = untypeable(text, layout)
    if bad:
        report.errors.append(
            f"{label}: characters that cannot be typed on the layout: {' '.join(f'U+{ord(c):04X}' for c in bad)}"
        )
    if LATIN_OR_DIGIT.search(text):
        report.errors.append(
            f"{label}: Latin letters or Latin/Arabic-Indic digits; use Pashto-style digits ۰-۹"
        )
    forbidden = sorted({c for c in text if c in FORBIDDEN_LETTERS})
    if forbidden:
        report.errors.append(
            f"{label}: Persian/Arabic/Urdu-only letters: {' '.join(f'U+{ord(c):04X}' for c in forbidden)}"
        )
    if "  " in text or text != text.strip():
        report.errors.append(f"{label}: stray or double spaces")


def lint_lessons(
    lessons: list[dict], layout, locales: dict[str, dict] | None = None
) -> Report:
    r = Report()
    seen: set[str] = set()
    introduced: set[str] = set()
    per_level = {lv: 0 for lv in LEVELS}
    used_anywhere: set[str] = set()
    draft = 0
    for d in sorted(lessons, key=lambda x: x.get("id", "")):
        lid = d.get("id", "?")
        label = f"lesson {lid}"
        m = LESSON_ID.match(lid)
        if not m:
            r.errors.append(f"{label}: id must look like L1-01")
            continue
        if lid in seen:
            r.errors.append(f"{label}: duplicate id")
        seen.add(lid)
        if d.get("level") != int(m.group(1)) or d.get("level") not in LEVELS:
            r.errors.append(f"{label}: level must be {m.group(1)} (matches the id)")
        per_level[int(m.group(1))] += 1
        if not d.get("title") or not d.get("intro"):
            r.errors.append(f"{label}: title and intro are required")
        if d.get("status", "draft") not in ("draft", "reviewed"):
            r.errors.append(f"{label}: status must be 'draft' or 'reviewed'")
        draft += d.get("status", "draft") == "draft"
        text, drill = d.get("text", ""), d.get("drill", "")
        if bool(text) == bool(drill):
            r.errors.append(f"{label}: exactly one of 'text' or 'drill' is required")
            continue
        body = text or drill
        check_text(label, body, layout, r)
        letters = _letters(body)
        if drill and len({c for c in drill if c != " "}) < 2:
            r.errors.append(f"{label}: a drill needs at least two different characters")
        if drill and int(d.get("length", 0)) < 30:
            r.errors.append(f"{label}: drill length must be at least 30")
        if int(d.get("pass_accuracy", 80)) not in range(50, 101):
            r.errors.append(f"{label}: pass_accuracy must be between 50 and 100")
        new = set(d.get("new", ""))
        if (
            int(m.group(1)) == 1
        ):  # Beginner: only letters that have been introduced so far
            if new & introduced:
                r.errors.append(
                    f"{label}: introduces letters already introduced: {''.join(sorted(new & introduced))}"
                )
            if new - letters:
                r.errors.append(
                    f"{label}: announces new letters that do not appear in it: {''.join(sorted(new - letters))}"
                )
            early = letters - introduced - new
            if early:
                r.errors.append(
                    f"{label}: uses letters before they are introduced: {''.join(sorted(early))}"
                )
            introduced |= new
        used_anywhere |= letters
        if locales:
            for code, loc in locales.items():
                for part in ("title", "intro"):
                    if f"lesson.{lid}.{part}" not in loc:
                        r.errors.append(
                            f"{label}: missing locale key lesson.{lid}.{part} in '{code}'"
                        )
    for lv in LEVELS:
        if per_level[lv] == 0:
            r.errors.append(f"level {lv} has no lessons")
    missing = [c for c in PASHTO_SPECIFIC if c not in used_anywhere]
    if missing:
        r.errors.append(
            f"Pashto-specific letters never practised in any lesson: {' '.join(missing)}"
        )
    r.stats = {
        "lessons": len(lessons),
        "per_level": per_level,
        "draft": draft,
        "reviewed": len(lessons) - draft,
    }
    if draft:
        r.warnings.append(
            f"{draft} of {len(lessons)} lessons are still drafts awaiting native-speaker review"
        )
    return r


def lint_pool(pool: dict, layout) -> Report:
    r = Report()
    for cat, items in pool.items():
        if cat not in POOL_LIMITS:
            r.errors.append(f"pool: unknown category '{cat}'")
            continue
        lo, hi = POOL_LIMITS[cat]
        if len(items) != len(set(items)):
            r.errors.append(f"pool/{cat}: duplicate entries")
        for i, item in enumerate(items):
            check_text(f"pool/{cat}[{i}]", item, layout, r)
            if not lo <= len(item) <= hi:
                r.errors.append(
                    f"pool/{cat}[{i}]: length {len(item)} outside {lo}-{hi}"
                )
        if not items:
            r.warnings.append(
                f"pool/{cat} is empty: practice shows 'no exercises' for it (needs sourced, reviewed texts)"
            )
    r.stats = {cat: len(v) for cat, v in pool.items()}
    return r
