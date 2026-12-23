"""Base class for all pages: scrolling body, title header, refresh hook."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QScrollArea, QFrame, QHBoxLayout

from ..kit import label, clear_layout


class Page(QWidget):
    title_key = ""
    subtitle_key = ""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.t = ctx.t
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        holder = QWidget()
        self.body = QVBoxLayout(holder)
        self.body.setContentsMargins(34, 28, 34, 34)
        self.body.setSpacing(18)
        scroll.setWidget(holder)
        outer.addWidget(scroll)
        if self.title_key:
            self.body.addWidget(label(self.t(self.title_key), "h1"))
            if self.subtitle_key:
                self.body.addWidget(label(self.t(self.subtitle_key), "muted", wrap=True))
        self.build()

    def build(self):
        """Create widgets once."""

    def refresh(self):
        """Reload data from the database."""

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()

    def info(self, text):
        self.ctx.toast(text)
