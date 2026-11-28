from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QProgressBar, QScrollArea, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ...i18n import tr, translator
from ..widgets.charts import BarChart, LineChart
from ..widgets.common import Card, StatCard, fmt_duration, tlabel

FILTERS = ["all", "lesson", "practice", "speed_test"]
CARDS = ["total_time", "sessions", "lessons", "avg_wpm", "best_wpm", "avg_raw", "avg_acc", "best_acc", "chars", "errors", "week_month"]
COLUMNS = ("date", "type", "wpm", "raw", "accuracy", "errors", "chars", "duration")


class StatisticsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.setObjectName("page")
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setObjectName("statsScroll")
        outer.addWidget(scroll)
        body = QWidget()
        body.setObjectName("statsContent")
        root = QVBoxLayout(body)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)
        scroll.setWidget(body)

        head = QHBoxLayout()
        head.addWidget(tlabel("stats.title", "pageTitle"), 1)
        head.addWidget(tlabel("stats.filter_label", "muted"))
        self.filter = QComboBox()
        translator.bind_combo(self.filter, "stats.filter.{}", FILTERS)
        self.filter.currentIndexChanged.connect(lambda _i: self.refresh())
        head.addWidget(self.filter)
        root.addLayout(head)

        grid = QGridLayout()
        self.cards = {k: StatCard(f"stats.{k}") for k in CARDS}
        for i, card in enumerate(self.cards.values()):
            grid.addWidget(card, i // 3, i % 3)
        root.addLayout(grid)

        prog = Card()                                   # learning progress: completed lessons per level
        prog.box.addWidget(tlabel("stats.progress_title", "sectionTitle"))
        self.level_rows = {}
        for lv in (1, 2, 3, 4):
            lbl, bar = QLabel(), QProgressBar()
            bar.setRange(0, 100)
            prog.box.addWidget(lbl)
            prog.box.addWidget(bar)
            self.level_rows[lv] = (lbl, bar)
        root.addWidget(prog)

        self.speed_chart, self.acc_chart = LineChart(), LineChart()
        self.min_chart, self.chars_chart = BarChart(), BarChart()
        charts = QGridLayout()
        for i, ch in enumerate((self.speed_chart, self.acc_chart, self.min_chart, self.chars_chart)):
            card = Card()
            card.box.addWidget(ch)
            charts.addWidget(card, i // 2, i % 2)
        root.addLayout(charts)

        root.addWidget(tlabel("stats.history", "sectionTitle"))
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setMinimumHeight(180)
        root.addWidget(self.table, 1)  # allow table to expand
        translator.watch(self.refresh)

    def refresh(self):
        p = self.ctx.progress
        stype = None if self.filter.currentData() in (None, "all") else self.filter.currentData()
        s, loc = p.summary(stype), translator.localize
        lessons = self.ctx.content.lessons()
        done = p.completed_keys()
        daily30 = p.daily.daily(30)
        c = self.cards
        c["total_time"].set_value(fmt_duration(s["total_seconds"]))
        c["sessions"].set_value(loc(s["sessions"]))
        c["lessons"].set_value(loc(f"{len(done & {l.key for l in lessons})} / {len(lessons)}"))
        c["avg_wpm"].set_value(loc(f"{s['avg_wpm']:.1f}"))
        c["best_wpm"].set_value(loc(f"{s['best_wpm']:.1f}"))
        c["avg_raw"].set_value(loc(f"{s['avg_raw_wpm']:.1f}"))
        c["avg_acc"].set_value(loc(f"{s['avg_accuracy']:.1f}%"))
        c["best_acc"].set_value(loc(f"{s['best_accuracy']:.1f}%"))
        c["chars"].set_value(loc(s["total_chars"]))
        c["errors"].set_value(loc(s["total_errors"]))
        c["week_month"].set_value(tr("stats.week_month_value", w=f"{sum(d['seconds'] for d in daily30[-7:]) / 60:.0f}",
                                     m=f"{sum(d['seconds'] for d in daily30) / 60:.0f}"))
        for lv, (d, n) in p.level_progress(lessons).items():
            lbl, bar = self.level_rows[lv]
            lbl.setText(tr("stats.level_progress", name=tr(f"level.{lv}"), done=d, total=n))
            bar.setValue(d * 100 // max(n, 1))
        hist = p.sessions.history(30, stype)
        self.speed_chart.title, self.acc_chart.title = tr("stats.chart_speed"), tr("stats.chart_acc")
        self.speed_chart.set_series([(tr("stats.series_net"), [r["wpm"] for r in hist], "secondary"),
                                     (tr("stats.series_raw"), [r["raw_wpm"] for r in hist], "primary")])
        self.acc_chart.set_series([("", [r["accuracy"] for r in hist], "success")], fixed_max=100)
        days = p.daily.daily(14)
        labels = [d["date"][5:] for d in days]
        self.min_chart.title, self.chars_chart.title = tr("stats.chart_days"), tr("stats.chart_chars")
        self.min_chart.set_data([d["seconds"] / 60 for d in days], labels)
        self.chars_chart.set_data([d["chars"] for d in days], labels)
        self.table.setHorizontalHeaderLabels([tr(f"stats.col.{k}") if k == "type" else tr(f"speed.col.{k}") for k in COLUMNS])
        rows = p.sessions.recent(20, stype)
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            vals = [r["created_at"][:16].replace("T", " "), tr(f"session.{r['session_type']}"), f"{r['wpm']:.1f}", f"{r['raw_wpm']:.1f}",
                    f"{r['accuracy']:.1f}%", str(r["incorrect_characters"]), str(r["total_characters"]), fmt_duration(r["duration"])]
            for j, v in enumerate(vals):
                self.table.setItem(i, j, QTableWidgetItem(loc(v)))
