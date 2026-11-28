from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ...i18n import tr, translator
from ...i18n.formatting import fmt_duration, fmt_result  # noqa: F401  (re-exported for the pages)


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(18, 14, 18, 14)


class StatCard(Card):
    def __init__(self, title_key: str, value: str = "-"):
        super().__init__()
        t = QLabel()
        translator.bind(t, title_key)
        t.setObjectName("muted")
        self.value = QLabel(value)
        self.value.setObjectName("cardValue")
        self.box.addWidget(t)
        self.box.addWidget(self.value)

    def set_value(self, v: str):
        self.value.setText(v)


def label(text: str, name: str = "") -> QLabel:
    l = QLabel(text)
    if name:
        l.setObjectName(name)
    return l


def tlabel(key: str, name: str = "", **kw) -> QLabel:
    """A QLabel whose text follows the interface language."""
    l = QLabel()
    if name:
        l.setObjectName(name)
    translator.bind(l, key, **kw)
    return l


def lesson_title(lesson) -> str:
    return tr(f"lesson.{lesson.id}.title", default=lesson.title)


def lesson_intro(lesson) -> str:
    return tr(f"lesson.{lesson.id}.intro", default=lesson.intro)


def lesson_code(lesson) -> str:
    return tr("lesson.code", id=lesson.id, level=lesson.level, num=lesson.id.rsplit("-", 1)[-1])
