"""Small reusable widgets: cards, tiles, chips, animated stack, toast, helpers."""
from PySide6.QtCore import (Qt, QPropertyAnimation, QEasingCurve, QTimer, Signal, QParallelAnimationGroup, QPoint)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QStackedWidget, QWidget,
                               QGraphicsOpacityEffect, QGraphicsDropShadowEffect, QMessageBox, QScrollArea, QLayout,
                               QGridLayout, QSizePolicy)

from .theme import C


def label(text="", kind=None, wrap=False, align=None):
    lb = QLabel(text)
    if kind:
        lb.setObjectName(kind)
    lb.setWordWrap(wrap)
    if align is not None:
        lb.setAlignment(align)
    return lb


def button(text="", kind=None, icon=None, chip=False, checkable=False, tip=None):
    b = QPushButton(text)
    if kind:
        b.setProperty("kind", kind)
    if chip:
        b.setProperty("chip", True)
        b.setCheckable(True)
    if checkable:
        b.setCheckable(True)
    if icon is not None:
        b.setIcon(icon)
    if tip:
        b.setToolTip(tip)
    b.setCursor(Qt.PointingHandCursor)
    return b


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


def hbox(*widgets, spacing=10, margins=(0, 0, 0, 0), stretch_end=False):
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for w in widgets:
        if w is None:
            lay.addStretch(1)
        else:
            lay.addWidget(w)
    if stretch_end:
        lay.addStretch(1)
    return lay


def confirm(parent, text, yes="OK", no="Cancel"):
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Question)
    box.setText(text)
    y = box.addButton(yes, QMessageBox.AcceptRole)
    box.addButton(no, QMessageBox.RejectRole)
    box.exec()
    return box.clickedButton() is y


class Card(QFrame):
    """Rounded panel. `hot=True` gives the accent border. Optional soft glow."""

    def __init__(self, hot=False, glow=False, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setProperty("hot", hot)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(18, 16, 18, 16)
        self.lay.setSpacing(10)
        if glow:
            fx = QGraphicsDropShadowEffect(self)
            fx.setBlurRadius(36)
            fx.setOffset(0, 6)
            fx.setColor(QColor(124, 58, 237, 90))
            self.setGraphicsEffect(fx)

    def add(self, w):
        self.lay.addWidget(w)
        return w

    def add_layout(self, l):
        self.lay.addLayout(l)
        return l


class StatTile(Card):
    def __init__(self, title, value="–", sub="", accent=C["purple"], parent=None):
        super().__init__(parent=parent)
        self.setMinimumHeight(112)
        self.lay.setSpacing(4)
        self.bar = QFrame()
        self.bar.setFixedSize(34, 4)
        self.bar.setStyleSheet(f"background:{accent}; border-radius:2px; border:none;")
        self.title = label(title, "muted")
        self.value = label(value, "big")
        self.sub = label(sub, "faint")
        for w in (self.bar, self.title, self.value, self.sub):
            self.lay.addWidget(w)

    def set(self, value, sub=None):
        self.value.setText(str(value))
        if sub is not None:
            self.sub.setText(sub)


class ChipGroup(QWidget):
    """Single or multi-select chips. `changed` emits the list of selected keys."""
    changed = Signal(list)

    def __init__(self, options, selected=(), multi=False, parent=None):
        super().__init__(parent)
        self.multi = multi
        self.buttons = {}
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        for key, text in options:
            b = button(text, chip=True)
            b.setChecked(key in selected)
            b.clicked.connect(lambda _=False, k=key: self._clicked(k))
            self.buttons[key] = b
            lay.addWidget(b)
        lay.addStretch(1)

    def _clicked(self, key):
        if not self.multi:
            for k, b in self.buttons.items():
                b.setChecked(k == key)
        elif not any(b.isChecked() for b in self.buttons.values()):
            self.buttons[key].setChecked(True)             # keep at least one selected
        self.changed.emit(self.selected())

    def selected(self):
        return [k for k, b in self.buttons.items() if b.isChecked()]

    def set_selected(self, keys):
        for k, b in self.buttons.items():
            b.setChecked(k in keys)


class WrapChips(QWidget):
    """Grid of toggle chips that wraps after `cols` columns (used for long option lists)."""
    changed = Signal(list)

    def __init__(self, options, selected=(), multi=True, cols=3, parent=None):
        super().__init__(parent)
        self.multi = multi
        self.buttons = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)
        for i, (key, text) in enumerate(options):
            b = button(text, chip=True)
            b.setChecked(key in selected)
            b.clicked.connect(lambda _=False, k=key: self._clicked(k))
            self.buttons[key] = b
            grid.addWidget(b, i // cols, i % cols)

    def _clicked(self, key):
        if not self.multi:
            for k, b in self.buttons.items():
                b.setChecked(k == key)
        elif not any(b.isChecked() for b in self.buttons.values()):
            self.buttons[key].setChecked(True)
        self.changed.emit(self.selected())

    def selected(self):
        return [k for k, b in self.buttons.items() if b.isChecked()]


class FadeStack(QStackedWidget):
    """Stacked widget with a short fade+slide transition between pages."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._anim = None

    def go(self, index):
        if index == self.currentIndex():
            return
        self.setCurrentIndex(index)
        w = self.currentWidget()
        fx = QGraphicsOpacityEffect(w)
        w.setGraphicsEffect(fx)
        a = QPropertyAnimation(fx, b"opacity", w)
        a.setDuration(260)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.finished.connect(lambda: w.setGraphicsEffect(None))
        self._anim = a
        a.start()


class Toast(QLabel):
    """Transient message in the bottom corner of a parent widget."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("card")
        self.setStyleSheet(f"background:{C['panel2']}; border:1px solid {C['purple']}; border-radius:12px; padding:10px 18px;")
        self.hide()
        self._fx = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._fx)
        self._anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)
        self._anim.finished.connect(self._done)

    def _done(self):
        if self._fx.opacity() < 0.05:
            self.hide()

    def show_text(self, text, ms=2200):
        self.setText(text)
        self.adjustSize()
        p = self.parentWidget()
        self.move((p.width() - self.width()) // 2, p.height() - self.height() - 28)
        self.raise_()
        self.show()
        self._anim.stop()
        self._anim.setDuration(180)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._timer.start(ms)

    def _fade_out(self):
        self._anim.stop()
        self._anim.setDuration(350)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.start()


def scroll_wrap(inner: QWidget):
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.NoFrame)
    sc.setWidget(inner)
    return sc
