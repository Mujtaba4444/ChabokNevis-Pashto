from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ...i18n import tr, translator
from .. import theme


class _Chart(QWidget):
    def __init__(self, title=""):
        super().__init__()
        self.title = title
        self.setMinimumHeight(170)

    def _frame(self, p, top):
        """Draw the chart title, axes and Y-axis labels."""
        c = theme.colors()
        rtl = translator.is_rtl

        # Chart title
        p.setPen(QColor(c["text"]))
        p.drawText(
            QRectF(8, 4, self.width() - 16, 22),
            (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter,
            self.title
        )

        # Reserve space above the plot for the title and legend
        plot = QRectF(40, 58, self.width() - 56, self.height() - 88)

        if top is None:
            p.setPen(QColor(c["muted"]))
            p.drawText(plot, Qt.AlignCenter, tr("chart.no_data"))
            return None, c

        # Chart axes
        p.setPen(QPen(QColor(c["border"]), 1))
        p.drawLine(plot.bottomLeft(), plot.bottomRight())
        p.drawLine(plot.topLeft(), plot.bottomLeft())

        # Y-axis labels
        p.setPen(QColor(c["muted"]))
        yx = self.width() - 38 if rtl else 0
        yalign = (
            Qt.AlignLeft | Qt.AlignVCenter
            if rtl
            else Qt.AlignRight | Qt.AlignVCenter
        )

        p.drawText(
            QRectF(yx, plot.top() - 8, 38, 16),
            yalign,
            translator.localize(f"{top:.0f}")
        )
        p.drawText(
            QRectF(yx, plot.bottom() - 8, 38, 16),
            yalign,
            translator.localize("0")
        )

        return plot, c


class LineChart(_Chart):
    """One or more series of values (oldest first)."""

    def __init__(self, title=""):
        super().__init__(title)
        self.series = []
        self.fixed_max = None

    def set_series(self, series, fixed_max=None):
        self.series = list(series)
        self.fixed_max = fixed_max
        self.update()

    def set_data(self, values, labels=None):
        """Set a single data series."""
        self.set_series([("", values, "secondary")])

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        peak = max(
            (v for _n, vals, _c in self.series for v in vals),
            default=0
        )

        top = None if peak <= 0 else (self.fixed_max or peak * 1.15)
        plot, c = self._frame(p, top)

        if plot is None:
            return

        # Draw chart lines and points
        for name, values, key in self.series:
            n = len(values)

            if not n:
                continue

            pts = [
                QPointF(
                    plot.left() + (
                        plot.width() * i / (n - 1)
                        if n > 1
                        else plot.width() / 2
                    ),
                    plot.bottom() - plot.height() * min(v, top) / top
                )
                for i, v in enumerate(values)
            ]

            path = QPainterPath(pts[0])

            for pt in pts[1:]:
                path.lineTo(pt)

            p.setPen(QPen(QColor(c[key]), 2.5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

            p.setBrush(QColor(c[key]))

            for pt in pts:
                p.drawEllipse(pt, 3.2, 3.2)

        # Draw legend below the title
        named = [(n, k) for n, _v, k in self.series if n]

        if len(named) > 1:
            x = 12 if translator.is_rtl else self.width() - 12

            for name, key in named:
                w = p.fontMetrics().horizontalAdvance(name) + 26
                x0 = x if translator.is_rtl else x - w

                p.setPen(QPen(QColor(c[key]), 3))
                p.drawLine(
                    QPointF(x0, 39),
                    QPointF(x0 + 16, 39)
                )

                p.setPen(QColor(c["muted"]))
                p.drawText(
                    QRectF(x0 + 20, 28, w - 20, 22),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    name
                )

                x = (
                    x + w + 6
                    if translator.is_rtl
                    else x - w - 6
                )


class BarChart(_Chart):
    def __init__(self, title=""):
        super().__init__(title)
        self.values = []
        self.labels = []

    def set_data(self, values, labels=None):
        self.values = list(values)
        self.labels = list(labels or [])
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        peak = max(self.values, default=0)

        plot, c = self._frame(
            p,
            None if peak <= 0 else peak * 1.15
        )

        if plot is None:
            return

        top = peak * 1.15
        n = len(self.values)

        if n == 0 or top <= 0:
            return

        slot = plot.width() / n

        # Draw bars
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c["secondary"]))

        for i, v in enumerate(self.values):
            h = plot.height() * v / top

            p.drawRoundedRect(
                QRectF(
                    plot.left() + i * slot + slot * 0.15,
                    plot.bottom() - h,
                    slot * 0.7,
                    h
                ),
                3,
                3
            )

        # Draw X-axis labels
        p.setPen(QColor(c["muted"]))

        for i in (0, n // 2, n - 1):
            if i < len(self.labels):
                p.drawText(
                    QRectF(
                        plot.left() + i * slot - 20,
                        plot.bottom() + 4,
                        slot + 40,
                        16
                    ),
                    Qt.AlignCenter,
                    translator.localize(self.labels[i])
                )
