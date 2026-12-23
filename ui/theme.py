"""Colours, fonts and the global Qt style sheet."""
from pathlib import Path

from PySide6.QtGui import QFontDatabase, QFont

from core.paths import resource_dir

C = dict(
    bg="#0B0F1F", bg2="#10162B", panel="#141B33", panel2="#1A2342", border="#27315A",
    text="#EAF0FF", muted="#8F9BC4", faint="#5B678F",
    purple="#A855F7", purple2="#7C3AED", blue="#38BDF8", blue2="#3B82F6",
    green="#34D399", amber="#FBBF24", red="#F87171", pink="#F472B6",
)

FONT_FAMILY = "Segoe UI"
_PREFERRED = ["Vazirmatn", "Vazir", "Vazirmatn UI"]


def load_fonts():
    """Register bundled Vazir/Vazirmatn fonts. Returns the family name that will be used."""
    global FONT_FAMILY
    fonts_dir = resource_dir() / "assets" / "fonts"
    families = []
    if fonts_dir.exists():
        for f in sorted(list(fonts_dir.glob("*.ttf")) + list(fonts_dir.glob("*.otf"))):
            fid = QFontDatabase.addApplicationFont(str(f))
            if fid >= 0:
                families += QFontDatabase.applicationFontFamilies(fid)
    for name in _PREFERRED:
        if name in families:
            FONT_FAMILY = name
            return name
    if families:
        FONT_FAMILY = families[0]
        return FONT_FAMILY
    # No bundled font: Tahoma and Segoe UI both contain Persian glyphs on Windows 10/11
    installed = set(QFontDatabase.families())
    for name in _PREFERRED + ["Segoe UI", "Tahoma"]:
        if name in installed:
            FONT_FAMILY = name
            break
    return FONT_FAMILY


def font_is_vazir():
    return FONT_FAMILY in _PREFERRED


def app_font(size=10):
    f = QFont(FONT_FAMILY, size)
    f.setStyleStrategy(QFont.PreferAntialias)
    return f


def qss(scale=1.0, rtl=False):
    s = lambda v: int(round(v * scale))
    align = "right" if rtl else "left"
    return f"""
* {{ font-family: "{FONT_FAMILY}", "Segoe UI", "Tahoma"; color: {C['text']}; font-size: {s(13)}px; }}
QMainWindow, QDialog, QWidget#root {{ background: {C['bg']}; }}
QWidget {{ background: transparent; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {C['border']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {C['purple2']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {C['border']}; border-radius: 4px; min-width: 30px; }}

QFrame#card {{ background: {C['panel']}; border: 1px solid {C['border']}; border-radius: 16px; }}
QFrame#card[hot="true"] {{ border: 1px solid {C['purple']}; background: {C['panel2']}; }}
QFrame#sidebar {{ background: {C['bg2']}; border: none; }}
QFrame#plain {{ background: transparent; border: none; }}

QLabel#h1 {{ font-size: {s(26)}px; font-weight: 700; }}
QLabel#h2 {{ font-size: {s(17)}px; font-weight: 700; }}
QLabel#h3 {{ font-size: {s(14)}px; font-weight: 600; }}
QLabel#muted {{ color: {C['muted']}; }}
QLabel#faint {{ color: {C['faint']}; font-size: {s(12)}px; }}
QLabel#big {{ font-size: {s(30)}px; font-weight: 800; }}
QLabel#chip {{ background: {C['panel2']}; border: 1px solid {C['border']}; border-radius: 10px; padding: 2px 10px; color: {C['muted']}; }}
QLabel#chipHot {{ background: rgba(168,85,247,0.18); border: 1px solid {C['purple']}; border-radius: 10px; padding: 2px 10px; color: {C['text']}; }}
QLabel#chipBlue {{ background: rgba(56,189,248,0.15); border: 1px solid {C['blue']}; border-radius: 10px; padding: 2px 10px; }}
QLabel#warn {{ color: {C['amber']}; }}

QPushButton {{ background: {C['panel2']}; border: 1px solid {C['border']}; border-radius: 10px; padding: {s(8)}px {s(16)}px; font-weight: 600; }}
QPushButton:hover {{ border: 1px solid {C['purple']}; background: #202B52; }}
QPushButton:pressed {{ background: {C['purple2']}; }}
QPushButton:disabled {{ color: {C['faint']}; border: 1px solid {C['panel2']}; }}
QPushButton[kind="primary"] {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C['purple2']}, stop:1 {C['blue2']}); border: none; }}
QPushButton[kind="primary"]:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C['purple']}, stop:1 {C['blue']}); }}
QPushButton[kind="danger"] {{ border: 1px solid {C['red']}; color: {C['red']}; }}
QPushButton[kind="danger"]:hover {{ background: rgba(248,113,113,0.15); }}
QPushButton[kind="ghost"] {{ background: transparent; border: 1px solid transparent; color: {C['muted']}; }}
QPushButton[kind="ghost"]:hover {{ color: {C['text']}; border: 1px solid {C['border']}; }}
QPushButton[chip="true"] {{ border-radius: 14px; padding: {s(5)}px {s(14)}px; color: {C['muted']}; }}
QPushButton[chip="true"]:checked {{ background: rgba(168,85,247,0.22); border: 1px solid {C['purple']}; color: {C['text']}; }}
QPushButton[nav="true"] {{ text-align: {align}; padding: {s(11)}px {s(14)}px; border-radius: 12px; border: none; background: transparent; color: {C['muted']}; font-size: {s(14)}px; }}
QPushButton[nav="true"]:hover {{ background: {C['panel']}; color: {C['text']}; }}
QPushButton[nav="true"]:checked {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(124,58,237,0.55), stop:1 rgba(59,130,246,0.25)); color: white; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QDateEdit, QPlainTextEdit {{
    background: {C['bg2']}; border: 1px solid {C['border']}; border-radius: 9px; padding: {s(6)}px {s(10)}px; selection-background-color: {C['purple2']}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus, QDateEdit:focus {{ border: 1px solid {C['purple']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {C['panel']}; border: 1px solid {C['border']}; selection-background-color: {C['purple2']}; outline: none; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: none; }}

QSlider::groove:horizontal {{ height: 6px; background: {C['border']}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C['purple']}, stop:1 {C['blue']}); border-radius: 3px; }}
QSlider::handle:horizontal {{ background: white; width: 16px; height: 16px; margin: -5px 0; border-radius: 8px; }}

QProgressBar {{ background: {C['border']}; border: none; border-radius: 5px; height: 10px; text-align: center; color: transparent; }}
QProgressBar::chunk {{ border-radius: 5px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C['purple']}, stop:1 {C['blue']}); }}

QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; color: {C['muted']}; padding: {s(9)}px {s(18)}px; border-radius: 10px; margin: 2px; font-weight: 600; }}
QTabBar::tab:selected {{ background: rgba(168,85,247,0.22); color: {C['text']}; }}
QTabBar::tab:hover {{ color: {C['text']}; }}

QTableWidget, QListWidget {{ background: transparent; border: none; gridline-color: {C['border']}; outline: none; }}
QTableWidget::item, QListWidget::item {{ padding: 6px; border-radius: 8px; }}
QTableWidget::item:selected, QListWidget::item:selected {{ background: rgba(168,85,247,0.25); color: {C['text']}; }}
QListWidget::item:hover {{ background: {C['panel2']}; }}
QHeaderView::section {{ background: transparent; color: {C['muted']}; border: none; border-bottom: 1px solid {C['border']}; padding: 6px; font-weight: 600; }}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid {C['border']}; background: {C['bg2']}; }}
QCheckBox::indicator:checked {{ background: {C['purple2']}; border: 1px solid {C['purple']}; }}
QToolTip {{ background: {C['panel2']}; color: {C['text']}; border: 1px solid {C['purple']}; padding: 6px; }}
QMenu {{ background: {C['panel']}; border: 1px solid {C['border']}; border-radius: 8px; padding: 6px; }}
QMenu::item {{ padding: 7px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {C['purple2']}; }}
QMessageBox {{ background: {C['panel']}; }}
"""
