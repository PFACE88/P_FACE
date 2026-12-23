"""MuscleForge - Ultimate Fitness Simulator. Entry point."""
import sys
import time
import traceback
from pathlib import Path

# Make imports work both from source and from a PyInstaller bundle
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from core.db import Database
from core.paths import resource_dir, data_dir
from ui import theme
from ui.context import AppContext
from ui.main_window import MainWindow
from ui.splash import Splash


def _log_crash(exc_type, exc, tb):
    try:
        (data_dir() / "crash.log").write_text("".join(traceback.format_exception(exc_type, exc, tb)), encoding="utf-8")
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc, tb)


def main():
    sys.excepthook = _log_crash
    app = QApplication(sys.argv)
    app.setApplicationName("MuscleForge")
    app.setOrganizationName("MuscleForge")
    ico = resource_dir() / "assets" / "icon.ico"
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))

    family = theme.load_fonts()
    app.setFont(theme.app_font(10))

    db = Database()
    ctx = AppContext(db)
    ctx.i18n.set_lang(db.get_setting("lang", "en"))

    texts = [ctx.t("splash_1"), ctx.t("splash_2"), ctx.t("splash_3"), ctx.t("splash_4")]
    splash = Splash(texts)
    splash.show()
    app.processEvents()

    def step(i, work=None):
        splash.set_progress((i + 1) / len(texts), texts[min(i, len(texts) - 1)])
        t0 = time.time()
        if work:
            work()
        while time.time() - t0 < 0.35:                    # let the loading animation breathe
            app.processEvents()
            time.sleep(0.01)

    holder = {}
    step(0, lambda: ctx.schedule())
    step(1, lambda: ctx.book.reload())
    step(2, lambda: holder.setdefault("win", MainWindow(ctx)))
    step(3)
    win = holder["win"]
    win.show()
    QTimer.singleShot(250, splash.close)
    code = app.exec()
    db.close()
    sys.exit(code)


if __name__ == "__main__":
    main()
