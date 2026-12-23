"""Animated loading screen."""
import math

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QElapsedTimer
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPen, QBrush, QFont, QRadialGradient, QGuiApplication
from PySide6.QtWidgets import QWidget

from .theme import C, FONT_FAMILY


class Splash(QWidget):
    def __init__(self, status_texts):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(560, 360)
        scr = QGuiApplication.primaryScreen().availableGeometry()
        self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)
        self.status_texts = status_texts
        self.progress = 0.0
        self.shown_progress = 0.0
        self.status = status_texts[0] if status_texts else ""
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def set_progress(self, value, text=None):
        self.progress = max(0.0, min(1.0, value))
        if text:
            self.status = text

    def _tick(self):
        self.shown_progress += (self.progress - self.shown_progress) * 0.12
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(8, 8, -8, -8)
        bg = QLinearGradient(r.topLeft(), r.bottomRight())
        bg.setColorAt(0, QColor(C["bg"]))
        bg.setColorAt(1, QColor("#1B1442"))
        p.setPen(QPen(QColor(C["purple2"]), 1.5))
        p.setBrush(QBrush(bg))
        p.drawRoundedRect(r, 26, 26)
        t = self.clock.elapsed() / 1000.0
        cx, cy = r.center().x(), r.top() + 120
        glow = QRadialGradient(cx, cy, 120)
        glow.setColorAt(0, QColor(124, 58, 237, 110))
        glow.setColorAt(1, QColor(124, 58, 237, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), 120, 120)
        # spinning ring of dots
        for i in range(14):
            a = t * 2.2 + i * math.tau / 14
            k = (i / 14)
            col = QColor(C["blue"] if i % 2 else C["purple"])
            col.setAlphaF(0.25 + 0.75 * k)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx + 54 * math.cos(a), cy + 54 * math.sin(a)), 3 + 4 * k, 3 + 4 * k)
        # dumbbell mark
        p.setPen(QPen(QColor("white"), 5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx - 22, cy), QPointF(cx + 22, cy))
        for dx in (-26, 26):
            p.drawLine(QPointF(cx + dx, cy - 14), QPointF(cx + dx, cy + 14))
        f = QFont(FONT_FAMILY)
        f.setPixelSize(34)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(QRectF(r.left(), cy + 78, r.width(), 46), Qt.AlignCenter, "MuscleForge")
        f.setPixelSize(13)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(C["muted"]))
        p.drawText(QRectF(r.left(), cy + 122, r.width(), 22), Qt.AlignCenter, self.status)
        bar = QRectF(r.left() + 90, r.bottom() - 40, r.width() - 180, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(C["border"]))
        p.drawRoundedRect(bar, 4, 4)
        g = QLinearGradient(bar.topLeft(), bar.topRight())
        g.setColorAt(0, QColor(C["purple"]))
        g.setColorAt(1, QColor(C["blue"]))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * self.shown_progress, bar.height()), 4, 4)
