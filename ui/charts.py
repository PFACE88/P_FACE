"""Native QPainter charts with hover tooltips and intro animation (no external plotting dependency).

All charts take plain Python data so they are easy to feed from SQL results.
"""
import math

from PySide6.QtCore import Qt, QPointF, QRectF, QPropertyAnimation, QEasingCurve, Property, QTimer
from PySide6.QtGui import (QColor, QPainter, QPen, QBrush, QLinearGradient, QPainterPath, QFont, QRadialGradient)
from PySide6.QtWidgets import QWidget, QToolTip

from .theme import C, FONT_FAMILY


def _nice_max(v):
    if v <= 0:
        return 1
    mag = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 5, 10):
        if v <= m * mag:
            return m * mag
    return 10 * mag


class _Base(QWidget):
    def __init__(self, parent=None, height=210):
        super().__init__(parent)
        self.setMinimumHeight(height)
        self.setMouseTracking(True)
        self._progress = 0.0
        self._hover = -1
        self.empty_text = "No data yet"
        self._anim = QPropertyAnimation(self, b"progress", self)
        self._anim.setDuration(700)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.num = lambda v: str(v)

    def get_progress(self):
        return self._progress

    def set_progress(self, v):
        self._progress = v
        self.update()

    progress = Property(float, get_progress, set_progress)

    def replay(self):
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def _font(self, size=10, bold=False):
        f = QFont(FONT_FAMILY, size)
        f.setBold(bold)
        return f

    def _draw_empty(self, p):
        p.setPen(QColor(C["faint"]))
        p.setFont(self._font(11))
        p.drawText(self.rect(), Qt.AlignCenter, self.empty_text)


class BarChart(_Base):
    """Vertical bars. data: list of (label, value). Optional `target` draws a dashed line."""

    def __init__(self, parent=None, height=210, color=C["purple"], unit=""):
        super().__init__(parent, height)
        self.data, self.color, self.unit, self.target = [], color, unit, None
        self.ymax = None

    def set_data(self, data, target=None, ymax=None):
        self.data, self.target, self.ymax = list(data), target, ymax
        self.replay()

    def _geom(self):
        return QRectF(40, 14, max(10, self.width() - 56), max(10, self.height() - 52))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.data or all(v == 0 for _, v in self.data) and self.target is None:
            return self._draw_empty(p)
        r = self._geom()
        top = self.ymax or _nice_max(max([v for _, v in self.data] + [self.target or 0]))
        p.setFont(self._font(9))
        for i in range(5):
            y = r.bottom() - r.height() * i / 4
            p.setPen(QPen(QColor(C["border"]), 1, Qt.DotLine))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(QColor(C["faint"]))
            p.drawText(QRectF(0, y - 9, r.left() - 6, 18), Qt.AlignRight | Qt.AlignVCenter, self.num(round(top * i / 4, 1)))
        n = len(self.data)
        slot = r.width() / n
        bw = min(38, slot * 0.58)
        step = max(1, math.ceil(n / max(1, int(r.width() // 54))))
        for i, (lab, v) in enumerate(self.data):
            h = r.height() * min(v / top, 1.0) * self._progress
            x = r.left() + slot * i + (slot - bw) / 2
            rect = QRectF(x, r.bottom() - h, bw, h)
            g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            c = QColor(self.color)
            g.setColorAt(0, c.lighter(125) if i == self._hover else c)
            g.setColorAt(1, QColor(C["blue2"]))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawRoundedRect(rect, 6, 6)
            if i % step == 0:
                p.setPen(QColor(C["muted"]))
                p.drawText(QRectF(x - 14, r.bottom() + 6, bw + 28, 18), Qt.AlignCenter, str(lab))
        if self.target:
            y = r.bottom() - r.height() * min(self.target / top, 1.0)
            p.setPen(QPen(QColor(C["green"]), 1.5, Qt.DashLine))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))

    def mouseMoveEvent(self, e):
        if not self.data:
            return
        r = self._geom()
        i = int((e.position().x() - r.left()) // (r.width() / len(self.data)))
        i = i if 0 <= i < len(self.data) else -1
        if i != self._hover:
            self._hover = i
            self.update()
        if i >= 0:
            lab, v = self.data[i]
            QToolTip.showText(e.globalPosition().toPoint(), f"{lab}: {self.num(round(v, 1))} {self.unit}".strip(), self)


class LineChart(_Base):
    """One or more series. series: list of dict(name, color, points=[(label, value)])."""

    def __init__(self, parent=None, height=220):
        super().__init__(parent, height)
        self.series = []
        self.ymin, self.ymax = None, None

    def set_series(self, series, ymin=None, ymax=None):
        self.series, self.ymin, self.ymax = series, ymin, ymax
        self.replay()

    def _geom(self):
        return QRectF(44, 16, max(10, self.width() - 62), max(10, self.height() - 56))

    def _bounds(self):
        vals = [v for s in self.series for _, v in s["points"]]
        lo = self.ymin if self.ymin is not None else min(0, min(vals))
        hi = self.ymax if self.ymax is not None else _nice_max(max(vals) if vals else 1)
        if hi <= lo:
            hi = lo + 1
        return lo, hi

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.series or not any(s["points"] for s in self.series):
            return self._draw_empty(p)
        r = self._geom()
        lo, hi = self._bounds()
        p.setFont(self._font(9))
        for i in range(5):
            y = r.bottom() - r.height() * i / 4
            p.setPen(QPen(QColor(C["border"]), 1, Qt.DotLine))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(QColor(C["faint"]))
            p.drawText(QRectF(0, y - 9, r.left() - 6, 18), Qt.AlignRight | Qt.AlignVCenter,
                       self.num(round(lo + (hi - lo) * i / 4, 1)))
        n = max(len(s["points"]) for s in self.series)
        xs = lambda i: r.left() + (r.width() * i / (n - 1) if n > 1 else r.width() / 2)
        ys = lambda v: r.bottom() - r.height() * (v - lo) / (hi - lo)
        labels = max(self.series, key=lambda s: len(s["points"]))["points"]
        step = max(1, math.ceil(n / max(1, int(r.width() // 60))))
        p.setPen(QColor(C["muted"]))
        for i, (lab, _) in enumerate(labels):
            if i % step == 0:
                p.drawText(QRectF(xs(i) - 30, r.bottom() + 8, 60, 18), Qt.AlignCenter, str(lab))
        p.save()
        p.setClipRect(QRectF(0, 0, r.left() + r.width() * self._progress + 8, self.height()))
        for s in self.series:
            pts = [QPointF(xs(i), ys(v)) for i, (_, v) in enumerate(s["points"])]
            if not pts:
                continue
            col = QColor(s["color"])
            path = QPainterPath(pts[0])
            for a, b in zip(pts, pts[1:]):                    # smooth curve through the points
                mx = (a.x() + b.x()) / 2
                path.cubicTo(QPointF(mx, a.y()), QPointF(mx, b.y()), b)
            if len(pts) > 1 and s.get("fill", True):
                fillp = QPainterPath(path)
                fillp.lineTo(pts[-1].x(), r.bottom())
                fillp.lineTo(pts[0].x(), r.bottom())
                fillp.closeSubpath()
                g = QLinearGradient(0, r.top(), 0, r.bottom())
                c1, c2 = QColor(col), QColor(col)
                c1.setAlpha(80)
                c2.setAlpha(0)
                g.setColorAt(0, c1)
                g.setColorAt(1, c2)
                p.fillPath(fillp, QBrush(g))
            p.setPen(QPen(col, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            p.setBrush(QColor(C["bg"]))
            for i, pt in enumerate(pts):
                p.setPen(QPen(col, 2))
                p.drawEllipse(pt, 5.0 if i == self._hover else 3.4, 5.0 if i == self._hover else 3.4)
        p.restore()
        if len(self.series) > 1:
            x = r.left()
            for s in self.series:
                p.setPen(QColor(s["color"]))
                p.setBrush(QColor(s["color"]))
                p.drawEllipse(QPointF(x + 5, 8), 4, 4)
                p.setPen(QColor(C["muted"]))
                p.drawText(QPointF(x + 14, 12), s["name"])
                x += 28 + len(s["name"]) * 7

    def mouseMoveEvent(self, e):
        if not self.series:
            return
        r = self._geom()
        n = max(len(s["points"]) for s in self.series)
        if n < 1:
            return
        i = round((e.position().x() - r.left()) / r.width() * (n - 1)) if n > 1 else 0
        i = min(max(i, 0), n - 1)
        if i != self._hover:
            self._hover = i
            self.update()
        lines = []
        for s in self.series:
            if i < len(s["points"]):
                lab, v = s["points"][i]
                lines.append(f"{s['name']} · {lab}: {self.num(round(v, 1))}" if len(self.series) > 1 else f"{lab}: {self.num(round(v, 1))}")
        QToolTip.showText(e.globalPosition().toPoint(), "\n".join(lines), self)


class RingChart(_Base):
    """Circular progress. value in 0..1; centre text is set by caller."""

    def __init__(self, parent=None, size=140, color=C["purple"]):
        super().__init__(parent, size)
        self.setFixedSize(size, size)
        self.value, self.color, self.center, self.caption = 0.0, color, "", ""

    def set_value(self, value, center="", caption=""):
        self.value, self.center, self.caption = max(0.0, min(1.0, value)), center, caption
        self.replay()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = 12
        r = QRectF(w, w, self.width() - 2 * w, self.height() - 2 * w)
        p.setPen(QPen(QColor(C["border"]), w, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(r, 0, 360 * 16)
        if self.value > 0:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            g.setColorAt(0, QColor(self.color))
            g.setColorAt(1, QColor(C["blue"]))
            p.setPen(QPen(QBrush(g), w, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(r, 90 * 16, int(-360 * 16 * self.value * self._progress))
        p.setPen(QColor(C["text"]))
        p.setFont(self._font(17, True))
        p.drawText(QRectF(0, 0, self.width(), self.height() * (0.55 if self.caption else 1.0)), Qt.AlignCenter, self.center)
        if self.caption:
            p.setPen(QColor(C["muted"]))
            p.setFont(self._font(9))
            p.drawText(QRectF(0, self.height() * 0.5, self.width(), self.height() * 0.25), Qt.AlignCenter, self.caption)


class HeatStrip(_Base):
    """Calendar-style grid of days (7 rows x N weeks). cells: list of (label, value 0..1) oldest first."""

    def __init__(self, parent=None, height=150, color=C["purple"]):
        super().__init__(parent, height)
        self.cells, self.color, self.start_weekday = [], color, 0

    def set_cells(self, cells, start_weekday=0):
        self.cells, self.start_weekday = list(cells), start_weekday
        self.replay()

    def _cell_rect(self, i, size, gap, x0, y0):
        idx = i + self.start_weekday
        return QRectF(x0 + (idx // 7) * (size + gap), y0 + (idx % 7) * (size + gap), size, size)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.cells:
            return self._draw_empty(p)
        gap = 4
        size = max(8, min(22, (self.height() - 8 - 6 * gap) / 7))
        for i, (lab, v) in enumerate(self.cells):
            rect = self._cell_rect(i, size, gap, 4, 4)
            c = QColor(self.color)
            if v <= 0:
                c = QColor(C["border"])
                c.setAlpha(140)
            else:
                c.setAlphaF(0.25 + 0.75 * min(v, 1.0) * self._progress)
            p.setPen(QPen(QColor(C["text"]), 1.5) if i == self._hover else Qt.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(rect, 5, 5)

    def mouseMoveEvent(self, e):
        gap = 4
        size = max(8, min(22, (self.height() - 8 - 6 * gap) / 7))
        for i, (lab, v) in enumerate(self.cells):
            if self._cell_rect(i, size, gap, 4, 4).contains(e.position()):
                if i != self._hover:
                    self._hover = i
                    self.update()
                QToolTip.showText(e.globalPosition().toPoint(), f"{lab}: {int(round(v * 100))}%", self)
                return
        self._hover = -1
        self.update()
