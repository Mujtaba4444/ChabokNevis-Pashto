"""Qt glue for core/fonts.py: picks a font that really covers the Pashto alphabet."""
from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase, QFontMetrics

from ..core import fonts as core

_coverage: dict[str, bool] = {}


def _covers(family: str) -> bool:
    if family not in _coverage:
        fm = QFontMetrics(QFont(family))
        _coverage[family] = not core.missing_glyphs(lambda c: fm.inFontUcs4(ord(c)))
    return _coverage[family]


def resolve_family(preferred: str = "", candidates=core.DEFAULT_CANDIDATES) -> str:
    return core.choose_family(set(QFontDatabase.families()), _covers, preferred, candidates)


def family_chain(preferred: str = "", candidates=core.DEFAULT_CANDIDATES) -> list[str]:
    return core.chain(resolve_family(preferred, candidates), candidates)


def ui_family_chain(meta: dict) -> list[str]:
    """Interface font: right-to-left languages get the best Pashto/Arabic-script font; others keep their list."""
    fonts = meta.get("fonts", core.DEFAULT_CANDIDATES)
    return family_chain("", fonts) if meta.get("rtl") else list(fonts)
