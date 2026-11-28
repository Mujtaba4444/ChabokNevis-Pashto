"""Checks lessons.json and pool.json against the Pashto layout and the content rules.

    python tools/lint_content.py

Exit code 0 = no errors (warnings are reminders for the reviewer), 1 = errors found."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.content_lint import lint_lessons, lint_pool  # noqa: E402
from app.core.layouts import load_layouts  # noqa: E402


def main() -> int:
    layout = load_layouts()["pashto_afghanistan"]
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))   # noqa: E731
    locales = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "app/i18n/locales").glob("*.json")}
    reports = [lint_lessons(load("content/pashto/lessons.json"), layout, locales), lint_pool(load("content/pashto/pool.json"), layout)]
    errors = [e for r in reports for e in r.errors]
    warnings = [w for r in reports for w in r.warnings]
    print("lessons:", reports[0].stats)
    print("pool:   ", reports[1].stats)
    for w in warnings:
        print("  warning:", w)
    for e in errors:
        print("  ERROR:  ", e)
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
