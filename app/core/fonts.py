"""Font selection logic without Qt (testable). The Qt glue is in app/ui/fonts.py.

A font is only useful for Pashto if it has glyphs for the Pashto-specific letters, so the app
checks coverage at runtime instead of trusting a font name."""
from __future__ import annotations

# every letter used on the Pashto keyboard layer we teach, incl. ټ ډ ړ ږ ښ ګ ڼ څ ځ ۍ ې ئ ؤ ۀ
PASHTO_CHECK = "ابپتټثجچحخدډذرړزژږسشښصضطظعغفقکګلمنڼوهۀيۍېئؤءځڅ"
DEFAULT_CANDIDATES = ["Vazirmatn", "Noto Naskh Arabic", "Noto Sans Arabic", "Segoe UI", "Tahoma", "Arial"]


def missing_glyphs(has_glyph, text: str = PASHTO_CHECK) -> list[str]:
    return [c for c in text if not has_glyph(c)]


def choose_family(installed, covers, preferred: str = "", candidates=DEFAULT_CANDIDATES) -> str:
    """An installed font explicitly chosen by the user wins; otherwise the first installed candidate
    that covers every Pashto letter; otherwise the first installed candidate; otherwise ''."""
    if preferred and preferred in installed:
        return preferred
    available = [c for c in candidates if c in installed]
    for family in available:
        if covers(family):
            return family
    return available[0] if available else ""


def chain(chosen: str, candidates=DEFAULT_CANDIDATES) -> list[str]:
    """Font family list for QFont.setFamilies: the chosen font first, then fallbacks."""
    return ([chosen] if chosen else []) + [c for c in candidates if c != chosen]
