"""Main window: sidebar navigation, animated page stack, toast, language switching."""
from datetime import date, timedelta

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QButtonGroup, QApplication, QFrame)

from core.paths import backup_dir, resource_dir
from .icons import nav_icon
from .kit import label, button, FadeStack, Toast
from .pages.dashboard import DashboardPage
from .pages.workout import WorkoutPage
from .pages.simulator import SimulatorPage
from .pages.gym import GymPage
from .pages.nutrition import NutritionPage
from .pages.progress import ProgressPage
from .pages.recovery import RecoveryPage
from .pages.settings import SettingsPage
from .theme import C, qss
from .welcome import WelcomeScreen

NAV = [("dashboard", "nav_dashboard", "home", DashboardPage), ("workout", "nav_workout", "workout", WorkoutPage),
       ("simulator", "nav_3d", "cube", SimulatorPage), ("gym", "nav_gym", "gym", GymPage),
       ("nutrition", "nav_nutrition", "food", NutritionPage), ("progress", "nav_progress", "chart", ProgressPage),
       ("recovery", "nav_recovery", "moon", RecoveryPage), ("settings", "nav_settings", "gear", SettingsPage)]


class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("MuscleForge — Ultimate Fitness Simulator")
        self.resize(1360, 860)
        self.setMinimumSize(1100, 700)
        ico = resource_dir() / "assets" / "icon.ico"
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))
        ctx.navigate = self.navigate
        ctx.relanguage = self.relanguage
        self.pages, self.keys, self.nav_buttons = {}, [], {}
        self._apply_style()
        self._build()

    # ---------- style / direction ----------
    def _apply_style(self):
        app = QApplication.instance()
        rtl = self.ctx.i18n.rtl
        app.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
        try:
            scale = float(self.ctx.db.get_setting("scale", "1.0"))
        except ValueError:
            scale = 1.0
        app.setStyleSheet(qss(scale, rtl))

    def _build(self):
        if self.ctx.is_first_run():
            self.setCentralWidget(WelcomeScreen(self.ctx, self._onboarded))
            self.centralWidget().setObjectName("root")
            return
        root = QWidget()
        root.setObjectName("root")
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(246)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 22, 16, 18)
        sl.setSpacing(6)
        logo = label("MuscleForge", "h1")
        logo.setStyleSheet(f"font-size:24px; font-weight:800; color:{C['purple']};")
        sl.addWidget(logo)
        sl.addWidget(label(self.ctx.t("tagline"), "faint"))
        sl.addSpacing(18)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.stack = FadeStack()
        self.pages, self.keys, self.nav_buttons = {}, [], {}
        for i, (key, tkey, ic, cls) in enumerate(NAV):
            b = button(self.ctx.t(tkey), checkable=True)
            b.setProperty("nav", True)
            b.setIcon(nav_icon(ic))
            b.setMinimumHeight(44)
            b.clicked.connect(lambda _=False, k=key: self.navigate(k))
            self.group.addButton(b)
            sl.addWidget(b)
            page = cls(self.ctx)
            self.pages[key] = page
            self.keys.append(key)
            self.nav_buttons[key] = b
            self.stack.addWidget(page)
        sl.addStretch(1)
        sl.addWidget(label(self.ctx.t("sidebar_footer"), "faint", wrap=True))
        lay.addWidget(side)
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.toast = Toast(root)
        self.ctx.toast = self.toast.show_text
        self.navigate("dashboard")

    def _onboarded(self):
        self._build()

    # ---------- navigation ----------
    def navigate(self, key, **kw):
        if key not in self.pages:
            return
        self.nav_buttons[key].setChecked(True)
        self.stack.go(self.keys.index(key))
        page = self.pages[key]
        if key == "simulator" and kw.get("ex_id"):
            page.open_exercise(kw["ex_id"])
        page.refresh()

    def relanguage(self, welcome=False, keep=None):
        """Rebuild the UI after a language / text-size / data change (deferred so the caller can finish)."""
        QTimer.singleShot(0, lambda: self._rebuild(welcome, keep))

    def _rebuild(self, welcome, keep):
        if keep:
            self.ctx.db.save_profile(**keep)
        self.ctx.i18n.set_lang(self.ctx.db.get_setting("lang", "en"))
        self._apply_style()
        current = None
        if not welcome and getattr(self, "keys", None):
            for k, b in getattr(self, "nav_buttons", {}).items():
                if b.isChecked():
                    current = k
        self._build()
        if current and current in self.pages:
            self.navigate(current)

    # ---------- shutdown ----------
    def closeEvent(self, e):
        try:
            if self.ctx.db.get_setting("auto_backup", "1") == "1":
                dest = backup_dir() / f"auto_{date.today():%Y%m%d}.db"
                self.ctx.db.backup(dest)
                autos = sorted(backup_dir().glob("auto_*.db"))
                for old in autos[:-7]:                     # keep the 7 most recent daily backups
                    old.unlink(missing_ok=True)
        except Exception:
            pass
        super().closeEvent(e)
