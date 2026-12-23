"""Vector icons drawn with QPainter (no image files, crisp at any DPI)."""
import math

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QBrush


def _pen(color, w):
    p = QPen(QColor(color), w)
    p.setCapStyle(Qt.RoundCap)
    p.setJoinStyle(Qt.RoundJoin)
    return p


def _draw(name, p: QPainter, s: float, color):
    """Draw icon `name` into a square of side s (units of 24 grid scaled)."""
    k = s / 24.0
    P = lambda x, y: QPointF(x * k, y * k)
    p.setPen(_pen(color, 1.9 * k))
    p.setBrush(Qt.NoBrush)
    if name == "home":
        path = QPainterPath(P(3, 11)); path.lineTo(P(12, 3)); path.lineTo(P(21, 11))
        p.drawPath(path)
        p.drawRoundedRect(QRectF(5.5 * k, 10 * k, 13 * k, 10.5 * k), 2 * k, 2 * k)
        p.drawLine(P(10, 20.5), P(10, 15)); p.drawLine(P(14, 20.5), P(14, 15)); p.drawLine(P(10, 15), P(14, 15))
    elif name == "workout":      # dumbbell
        p.drawLine(P(7, 12), P(17, 12))
        for x0 in (3.5, 18.5):
            p.drawRoundedRect(QRectF(x0 * k, 7.5 * k, 2 * k, 9 * k), k, k)
        for x0 in (6, 16):
            p.drawRoundedRect(QRectF(x0 * k, 5.5 * k, 2 * k, 13 * k), k, k)
    elif name == "cube":
        path = QPainterPath(P(12, 2.5)); path.lineTo(P(20.5, 7.2)); path.lineTo(P(20.5, 16.8))
        path.lineTo(P(12, 21.5)); path.lineTo(P(3.5, 16.8)); path.lineTo(P(3.5, 7.2)); path.closeSubpath()
        p.drawPath(path)
        p.drawLine(P(3.5, 7.2), P(12, 12)); p.drawLine(P(20.5, 7.2), P(12, 12)); p.drawLine(P(12, 12), P(12, 21.5))
    elif name == "gym":          # barbell plates
        p.drawLine(P(2.5, 12), P(21.5, 12))
        p.drawRoundedRect(QRectF(5 * k, 6 * k, 3 * k, 12 * k), 1.2 * k, 1.2 * k)
        p.drawRoundedRect(QRectF(16 * k, 6 * k, 3 * k, 12 * k), 1.2 * k, 1.2 * k)
    elif name == "food":         # fork and bowl-ish: apple
        path = QPainterPath(P(12, 8))
        path.cubicTo(P(8, 4.5), P(3.5, 7.5), P(4.5, 13)); path.cubicTo(P(5.5, 18.5), P(9, 21.5), P(12, 20))
        path.cubicTo(P(15, 21.5), P(18.5, 18.5), P(19.5, 13)); path.cubicTo(P(20.5, 7.5), P(16, 4.5), P(12, 8))
        p.drawPath(path)
        p.drawLine(P(12, 8), P(12.5, 3.5)); p.drawLine(P(12.5, 4.5), P(15.5, 3))
    elif name == "chart":
        p.drawLine(P(4, 3.5), P(4, 20)); p.drawLine(P(4, 20), P(20.5, 20))
        path = QPainterPath(P(7, 15)); path.lineTo(P(11, 10.5)); path.lineTo(P(14, 13)); path.lineTo(P(20, 6))
        p.drawPath(path)
    elif name == "moon":
        path = QPainterPath(P(20, 14.5))
        path.cubicTo(P(14, 18), P(6.5, 13.5), P(8.5, 5)); path.cubicTo(P(3.5, 6), P(2, 14), P(7, 18.5))
        path.cubicTo(P(12, 22.5), P(19, 20), P(20, 14.5))
        p.drawPath(path)
    elif name == "gear":
        p.drawEllipse(P(12, 12), 3.2 * k, 3.2 * k)
        for i in range(8):
            a = i * math.pi / 4
            p.drawLine(P(12 + 6.6 * math.cos(a), 12 + 6.6 * math.sin(a)), P(12 + 9 * math.cos(a), 12 + 9 * math.sin(a)))
        p.drawEllipse(P(12, 12), 6.4 * k, 6.4 * k)
    elif name == "play":
        p.setBrush(QColor(color)); p.setPen(Qt.NoPen)
        path = QPainterPath(P(7, 4.5)); path.lineTo(P(19, 12)); path.lineTo(P(7, 19.5)); path.closeSubpath()
        p.drawPath(path)
    elif name == "pause":
        p.setBrush(QColor(color)); p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(6 * k, 5 * k, 4 * k, 14 * k), k, k)
        p.drawRoundedRect(QRectF(14 * k, 5 * k, 4 * k, 14 * k), k, k)
    elif name == "replay":
        p.drawArc(QRectF(4 * k, 4 * k, 16 * k, 16 * k), 40 * 16, 280 * 16)
        p.setBrush(QColor(color))
        path = QPainterPath(P(17, 1.5)); path.lineTo(P(19.5, 7)); path.lineTo(P(13.5, 6.8)); path.closeSubpath()
        p.drawPath(path)
    elif name == "plus":
        p.drawLine(P(12, 5), P(12, 19)); p.drawLine(P(5, 12), P(19, 12))
    elif name == "trash":
        p.drawLine(P(4.5, 6.5), P(19.5, 6.5)); p.drawLine(P(9.5, 6.5), P(9.5, 4)); p.drawLine(P(14.5, 6.5), P(14.5, 4))
        p.drawLine(P(9.5, 4), P(14.5, 4))
        path = QPainterPath(P(6.5, 6.5)); path.lineTo(P(7.5, 20)); path.lineTo(P(16.5, 20)); path.lineTo(P(17.5, 6.5))
        p.drawPath(path)
    elif name == "edit":
        path = QPainterPath(P(4, 20)); path.lineTo(P(4.8, 15.8)); path.lineTo(P(16.5, 4.1)); path.lineTo(P(19.9, 7.5))
        path.lineTo(P(8.2, 19.2)); path.closeSubpath()
        p.drawPath(path)
    elif name == "check":
        path = QPainterPath(P(4.5, 12.5)); path.lineTo(P(9.5, 17.5)); path.lineTo(P(19.5, 6.5))
        p.drawPath(path)
    elif name == "flame":
        path = QPainterPath(P(12, 2.5))
        path.cubicTo(P(13, 8), P(19, 9), P(18, 15.5)); path.cubicTo(P(17.5, 19.5), P(14.5, 21.5), P(12, 21.5))
        path.cubicTo(P(8.5, 21.5), P(5.5, 19), P(6, 14.5)); path.cubicTo(P(6.3, 12), P(8, 10.5), P(8.5, 8.5))
        path.cubicTo(P(10, 9.5), P(10.5, 10), P(11, 11)); path.cubicTo(P(12.5, 8.5), P(12.5, 5), P(12, 2.5))
        p.drawPath(path)
    elif name == "save":
        p.drawRoundedRect(QRectF(4 * k, 4 * k, 16 * k, 16 * k), 2 * k, 2 * k)
        p.drawRect(QRectF(8 * k, 4 * k, 8 * k, 5 * k)); p.drawRect(QRectF(7.5 * k, 13 * k, 9 * k, 7 * k))
    elif name == "swap":
        p.drawLine(P(4, 8), P(19, 8)); p.drawLine(P(15, 4.5), P(19, 8)); p.drawLine(P(15, 11.5), P(19, 8))
        p.drawLine(P(20, 16), P(5, 16)); p.drawLine(P(9, 12.5), P(5, 16)); p.drawLine(P(9, 19.5), P(5, 16))
    elif name == "timer":
        p.drawEllipse(P(12, 13.5), 7.5 * k, 7.5 * k)
        p.drawLine(P(12, 13.5), P(12, 9)); p.drawLine(P(9.5, 3), P(14.5, 3))
    elif name == "bolt":
        path = QPainterPath(P(13.5, 2.5)); path.lineTo(P(5.5, 13.5)); path.lineTo(P(11.5, 13.5)); path.lineTo(P(10.5, 21.5))
        path.lineTo(P(18.5, 10.5)); path.lineTo(P(12.5, 10.5)); path.closeSubpath()
        p.drawPath(path)
    elif name == "eye":
        path = QPainterPath(P(2.5, 12)); path.cubicTo(P(6, 5.5), P(18, 5.5), P(21.5, 12))
        path.cubicTo(P(18, 18.5), P(6, 18.5), P(2.5, 12)); p.drawPath(path)
        p.drawEllipse(P(12, 12), 3 * k, 3 * k)
    else:
        p.drawEllipse(P(12, 12), 8 * k, 8 * k)


_CACHE = {}


def icon(name, color="#EAF0FF", size=22):
    key = (name, color, size)
    if key in _CACHE:
        return _CACHE[key]
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    _draw(name, p, size * scale, color)
    p.end()
    pm.setDevicePixelRatio(scale)
    ic = QIcon(pm)
    _CACHE[key] = ic
    return ic


def nav_icon(name, active=False):
    """Two-state icon for sidebar buttons."""
    ic = QIcon()
    muted = icon(name, "#8F9BC4", 22).pixmap(22, 22)
    white = icon(name, "#FFFFFF", 22).pixmap(22, 22)
    ic.addPixmap(muted, QIcon.Normal, QIcon.Off)     # idle
    ic.addPixmap(white, QIcon.Active, QIcon.Off)     # hover
    ic.addPixmap(white, QIcon.Normal, QIcon.On)      # checked (current page)
    ic.addPixmap(white, QIcon.Active, QIcon.On)
    return ic
