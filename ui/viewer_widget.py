"""Interactive 3D exercise viewer (software renderer on QPainter).

Drag = orbit, wheel = zoom, double-click = reset camera. Play/pause/replay/speed/scrub via methods.
The geometry comes from viewer3d.scene, which the automated tests also render, so what is tested is
what is drawn here.
"""
import math

from PySide6.QtCore import Qt, QTimer, QElapsedTimer, QPointF, QRectF, Signal
from PySide6.QtGui import (QImage, QColor, QPainter, QPainterPath, QPolygonF, QLinearGradient, QRadialGradient, QPen, QBrush,
                           QFont)
from PySide6.QtWidgets import QWidget

from engines.animations import ANIMS
from viewer3d.scene import build_scene, default_camera, Camera
from .theme import C, FONT_FAMILY

VIEWS = {"side": (0.0, 12.0), "front": (90.0, 10.0), "back": (-90.0, 10.0), "top": (0.0, 84.0), "angle": (42.0, 20.0)}


def _qc(rgb, alpha=1.0):
    c = QColor(*rgb)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


class ViewerWidget(QWidget):
    phaseChanged = Signal(str)
    positionChanged = Signal(float)
    playingChanged = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 300)
        self.setMouseTracking(False)
        self.setCursor(Qt.OpenHandCursor)
        self.anim_id = None
        self.phase = 0.0
        self.playing = False
        self.speed = 1.0
        self.show_muscles = True
        self.show_guides = True
        self.show_floor = True
        self.labels = {}
        self.figure = "male"            # "male" | "female"
        self.cam = Camera()
        self._home_cam = Camera()
        self._drag = None
        self._last_phase_key = None
        self._pulse = 0.0
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

    # ---------- control API ----------
    def set_exercise(self, anim_id, labels=None, autoplay=True):
        if anim_id not in ANIMS:
            return
        self.anim_id = anim_id
        self.labels = labels or {}
        self.phase = 0.0
        self._home_cam = default_camera(anim_id, max(0.5, self.width() / max(1, self.height())))
        self.cam = Camera(**self._home_cam.__dict__)
        self._last_phase_key = None
        self.set_playing(autoplay)
        self.update()

    def set_playing(self, on):
        if on != self.playing:
            self.playing = on
            self.playingChanged.emit(on)
        self.clock.restart()

    def toggle(self):
        self.set_playing(not self.playing)

    def replay(self):
        self.phase = 0.0
        self.set_playing(True)

    def start_position(self):
        self.phase = 0.0
        self.set_playing(False)
        self._emit_phase()
        self.update()

    def set_speed(self, s):
        self.speed = max(0.1, min(3.0, s))

    def set_phase(self, p):
        self.phase = p % 1.0
        self._emit_phase()
        self.update()

    def set_view(self, name):
        if name in VIEWS and self.anim_id:
            az, el = VIEWS[name]
            self.cam.az, self.cam.el = az, el
            self.update()

    def reset_camera(self):
        if self.anim_id:
            self.cam = Camera(**self._home_cam.__dict__)
            self.update()

    def duration(self):
        return ANIMS[self.anim_id].duration if self.anim_id else 1.0

    def current_phase_key(self):
        if not self.anim_id:
            return None
        key = None
        for start, k in ANIMS[self.anim_id].phases:
            if self.phase >= start:
                key = k
        return key

    # ---------- internals ----------
    def _emit_phase(self):
        k = self.current_phase_key()
        if k != self._last_phase_key:
            self._last_phase_key = k
            self.phaseChanged.emit(k or "")

    def _tick(self):
        dt = self.clock.restart() / 1000.0
        dt = min(dt, 0.1)
        self._pulse += dt
        if self.playing and self.anim_id and self.isVisible():
            self.phase = (self.phase + dt * self.speed / self.duration()) % 1.0
            self.positionChanged.emit(self.phase)
            self._emit_phase()
        if self.isVisible():
            self.update()

    def mousePressEvent(self, e):
        self._drag = e.position()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self._drag is None:
            return
        d = e.position() - self._drag
        self._drag = e.position()
        self.cam.az -= d.x() * 0.45
        self.cam.el = max(-5.0, min(88.0, self.cam.el + d.y() * 0.35))

    def mouseReleaseEvent(self, e):
        self._drag = None
        self.setCursor(Qt.OpenHandCursor)

    def mouseDoubleClickEvent(self, e):
        self.reset_camera()

    def wheelEvent(self, e):
        steps = e.angleDelta().y() / 120.0
        self.cam.dist = max(1.2, min(9.0, self.cam.dist * (0.9 ** steps)))
        e.accept()

    # ---------- painting ----------
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        w, h = self.width(), self.height()
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0, QColor(13, 17, 38))
        bg.setColorAt(1, QColor(26, 31, 62))
        p.fillRect(self.rect(), bg)
        glow = QRadialGradient(w * 0.5, h * 0.62, max(w, h) * 0.55)
        glow.setColorAt(0, QColor(124, 58, 237, 55))
        glow.setColorAt(1, QColor(124, 58, 237, 0))
        p.fillRect(self.rect(), glow)
        if not self.anim_id:
            p.setPen(QColor(C["faint"]))
            p.drawText(self.rect(), Qt.AlignCenter, "—")
            return
        # the mesh is rasterised on the CPU: full resolution when paused, a little lower while moving
        k = min(1.0, (640 if self.playing or self._drag is not None else 960) / max(1, h))
        rw, rh = max(1, int(w * k)), max(1, int(h * k))
        prims, _, _ = build_scene(self.anim_id, self.phase, self.cam, rw, rh, labels=self.labels, figure=self.figure,
                                  show_muscles=self.show_muscles, show_guides=self.show_guides,
                                  show_floor=self.show_floor, pulse=self._pulse)
        f = QFont(FONT_FAMILY)
        f.setPixelSize(12)
        p.setFont(f)
        p.scale(w / rw, h / rh)
        for q in prims:
            self._draw(p, q)

    def _draw(self, p, q):
        t = q["t"]
        al = q.get("alpha", 1.0)
        if t == "image":
            h, w = q["rgba"].shape[:2]
            buf = q["rgba"].tobytes()
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(0, 0, QImage(buf, w, h, 4 * w, QImage.Format_RGBA8888))
        elif t == "line":
            pen = QPen(_qc(q["color"], al), q["width"])
            pen.setCapStyle(Qt.RoundCap)
            if q.get("dash"):
                pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            (x0, y0), (x1, y1) = q["pts"]
            p.drawLine(QPointF(x0, y0), QPointF(x1, y1))
        elif t == "poly":
            poly = QPolygonF([QPointF(x, y) for x, y in q["pts"]])
            p.setPen(QPen(_qc(q["outline"], 0.5), 1) if q.get("outline") else Qt.NoPen)
            p.setBrush(_qc(q["color"], al))
            p.drawPolygon(poly)
        elif t == "capsule":
            self._capsule(p, q, al)
        elif t == "sphere":
            cx, cy = q["c"]
            r = q["r"]
            g = QRadialGradient(QPointF(cx - r * 0.35, cy - r * 0.4), r * 1.4)
            g.setColorAt(0, _qc((205, 215, 240), al))
            g.setColorAt(0.55, _qc(q["color"], al))
            g.setColorAt(1, _qc((86, 98, 140), al))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(cx, cy), r, r)
        elif t == "text":
            p.setPen(_qc(q["color"], 1.0))
            x, y = q["pos"]
            p.drawText(QPointF(x, y), q["text"])

    @staticmethod
    def _capsule_path(ax, ay, bx, by, ra, rb):
        ang = math.atan2(by - ay, bx - ax) + math.pi / 2
        dx, dy = math.cos(ang), math.sin(ang)
        path = QPainterPath()
        path.setFillRule(Qt.WindingFill)
        path.addPolygon(QPolygonF([QPointF(ax + dx * ra, ay + dy * ra), QPointF(bx + dx * rb, by + dy * rb),
                                   QPointF(bx - dx * rb, by - dy * rb), QPointF(ax - dx * ra, ay - dy * ra)]))
        path.addEllipse(QPointF(ax, ay), ra, ra)
        path.addEllipse(QPointF(bx, by), rb, rb)
        return path, dx, dy

    def _capsule(self, p, q, al):
        ax, ay = q["a"]
        bx, by = q["b"]
        ra, rb = q["ra"], q["rb"]
        if q.get("flat"):
            path, _, _ = self._capsule_path(ax, ay, bx, by, ra, rb)
            p.fillPath(path, _qc(q["color"], al))
            return
        if q.get("glow"):
            col = q["color"]
            for k, a2 in ((1.55, 0.10), (1.25, 0.18)):
                path, _, _ = self._capsule_path(ax, ay, bx, by, ra * k, rb * k)
                p.fillPath(path, _qc(col, a2 * al))
            path, _, _ = self._capsule_path(ax, ay, bx, by, ra, rb)
            p.fillPath(path, _qc(col, al))
            return
        outline, dx, dy = self._capsule_path(ax, ay, bx, by, ra * 1.07, rb * 1.07)
        p.fillPath(outline, _qc((70, 80, 120)))
        path, dx, dy = self._capsule_path(ax, ay, bx, by, ra, rb)
        r = (ra + rb) / 2
        mx, my = (ax + bx) / 2, (ay + by) / 2
        g = QLinearGradient(QPointF(mx - dx * r, my - dy * r), QPointF(mx + dx * r, my + dy * r))
        g.setColorAt(0.0, _qc((205, 215, 240)))
        g.setColorAt(0.4, _qc(q["color"]))
        g.setColorAt(1.0, _qc((92, 104, 150)))
        p.fillPath(path, QBrush(g))
