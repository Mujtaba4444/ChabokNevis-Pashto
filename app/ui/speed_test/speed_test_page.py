from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QPushButton, QVBoxLayout, QWidget)

from ...core.constants import SPEED_TEST_DURATIONS
from ...engine.statistics_engine import is_personal_best
from ...i18n import tr, translator
from ..widgets.common import Card, fmt_duration, label, tlabel
from ..widgets.typing_panel import TypingPanel


class SpeedTestPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.setObjectName("page")
        self.ctx = ctx
        self._last = None
        self._record = False
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.addWidget(tlabel("speed.title", "pageTitle"))
        bar = QHBoxLayout()
        self.group = QButtonGroup(self)
        for i, (secs, _text) in enumerate(SPEED_TEST_DURATIONS):
            b = QPushButton(); translator.bind(b, f"speed.dur.{secs}"); b.setCheckable(True); b.setChecked(i == 1)
            self.group.addButton(b, secs); bar.addWidget(b)
        start = QPushButton(); translator.bind(start, "speed.start"); translator.bind(start, "speed.start_tip", "setToolTip")
        start.setObjectName("primary"); start.clicked.connect(self.start)
        bar.addWidget(start); bar.addStretch()
        root.addLayout(bar)
        self.panel = TypingPanel(ctx)
        self.panel.finished.connect(self._done)
        root.addWidget(self.panel, 1)
        self.result = Card()
        self.result_lbl = label("", "sectionTitle")
        self.detail = label("", "muted")
        self.result.box.addWidget(self.result_lbl); self.result.box.addWidget(self.detail)
        self.result.hide()
        root.addWidget(self.result)
        translator.watch(self._retranslate)

    def _retranslate(self):
        self._show_result()

    def start(self):
        secs = self.group.checkedId()
        gen = self.ctx.content.practice_text
        self._last = None
        self.result.hide()
        text = gen("sentences", 2, 300)
        if not text:
            self.detail.setText(tr("content.empty"))
            self.result_lbl.setText("")
            self.result.show()
            return
        self.panel.start(text, duration=secs, extender=lambda: gen("sentences", 2, 150))

    def _done(self, res):
        previous_best = self.ctx.progress.sessions.best_wpm("speed_test")
        self.ctx.progress.record_session("speed_test", self.ctx.content.variant, res)
        self._last = res
        self._record = is_personal_best(res["wpm"], previous_best)
        self._show_result()

    def _show_result(self):
        res = self._last
        if not res:
            return
        title = tr("speed.result", wpm=f"{res['wpm']:.1f}", raw=f"{res.get('raw_wpm', res['wpm']):.1f}", acc=f"{res['accuracy']:.1f}")
        self.result_lbl.setText(title + (("   " + tr("speed.record")) if self._record else ""))
        self.detail.setText(tr("speed.detail", c=res["correct_characters"], i=res["incorrect_characters"], u=res.get("uncorrected_errors", 0),
                               t=res["total_characters"], d=fmt_duration(res["duration"])))
        self.result.show()

    def hideEvent(self, e):
        self.panel.stop()
        super().hideEvent(e)
