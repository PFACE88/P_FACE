"""Settings: language, text size, profile, backup/restore, data reset, about."""
import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QFileDialog,
                               QCheckBox, QMessageBox)

from core.i18n import LANGS
from core.paths import data_dir, backup_dir
from ..icons import icon
from ..kit import Card, label, button, ChipGroup, confirm
from ..theme import font_is_vazir, FONT_FAMILY
from .base import Page

WIPE_TABLES = ["workout_log", "gym_log", "gym_plan", "meal_plan", "meal_log", "custom_foods", "sleep_log", "recovery_log", "schedule"]


class SettingsPage(Page):
    title_key = "nav_settings"
    subtitle_key = "set_sub"

    def build(self):
        db = self.ctx.db
        # ---- language & look
        c = Card()
        c.add(label(self.t("set_language"), "h2"))
        self.lang = ChipGroup([(k, v) for k, v in LANGS.items()], [self.ctx.i18n.lang])
        self.lang.changed.connect(self._lang)
        c.add(self.lang)
        c.add(label(self.t("set_text_size"), "h3"))
        self.scale = ChipGroup([("0.9", self.t("size_small")), ("1.0", self.t("size_normal")), ("1.15", self.t("size_large"))],
                               [db.get_setting("scale", "1.0")])
        self.scale.changed.connect(self._scale)
        c.add(self.scale)
        c.add(label(self.t("set_font_ok") if font_is_vazir() else self.t("set_font_missing", font=FONT_FAMILY), "faint", wrap=True))
        self.body.addWidget(c)

        # ---- profile
        p = self.ctx.profile()
        pc = Card()
        pc.add(label(self.t("set_profile"), "h2"))
        self.name = QLineEdit(p.get("name") or "")
        self.name.setPlaceholderText(self.t("welcome_name"))
        self.age, self.height, self.weight = QSpinBox(), QSpinBox(), QDoubleSpinBox()
        self.age.setRange(8, 90)
        self.age.setValue(int(p.get("age") or 16))
        self.height.setRange(100, 230)
        self.height.setValue(int(p.get("height_cm") or 165))
        self.height.setSuffix(" cm")
        self.weight.setRange(25, 200)
        self.weight.setDecimals(1)
        self.weight.setValue(float(p.get("weight_kg") or 55))
        self.weight.setSuffix(" kg")
        self.sex = QComboBox()
        self.sex.addItem(self.t("sex_male"), "male")
        self.sex.addItem(self.t("sex_female"), "female")
        self.sex.setCurrentIndex(0 if self.ctx.sex() == "male" else 1)
        self.act = QComboBox()
        for k in ("light", "moderate", "active"):
            self.act.addItem(self.t("act_" + k), k)
        self.act.setCurrentIndex(max(0, self.act.findData(self.ctx.activity())))
        for w, k in ((self.name, "welcome_name"), (self.age, "welcome_age"), (self.height, "welcome_height"),
                     (self.weight, "welcome_weight"), (self.sex, "welcome_sex"), (self.act, "welcome_activity")):
            pc.add(label(self.t(k), "muted"))
            pc.add(w)
        b = button(self.t("save"), "primary", icon("save", "#FFFFFF"))
        b.clicked.connect(self._save_profile)
        pc.add(b)
        self.body.addWidget(pc)

        # ---- data
        dc = Card()
        dc.add(label(self.t("set_data"), "h2"))
        dc.add(label(self.t("set_data_note", path=str(data_dir())), "muted", wrap=True))
        self.auto = QCheckBox(self.t("set_auto_backup"))
        self.auto.setChecked(db.get_setting("auto_backup", "1") == "1")
        self.auto.toggled.connect(lambda v: db.set_setting("auto_backup", "1" if v else "0"))
        dc.add(self.auto)
        row = QHBoxLayout()
        b1 = button(self.t("set_backup_now"), "primary", icon("save", "#FFFFFF"))
        b1.clicked.connect(self._backup)
        b2 = button(self.t("set_restore"))
        b2.clicked.connect(self._restore)
        b3 = button(self.t("set_open_folder"), "ghost")
        b3.clicked.connect(self._open_folder)
        for w in (b1, b2, b3):
            row.addWidget(w)
        row.addStretch(1)
        dc.add_layout(row)
        b4 = button(self.t("set_wipe"), "danger", icon("trash", "#F87171"))
        b4.clicked.connect(self._wipe)
        dc.add(b4)
        self.body.addWidget(dc)

        # ---- about
        ac = Card()
        ac.add(label("MuscleForge — Ultimate Fitness Simulator", "h2"))
        ac.add(label(self.t("about_text"), "muted", wrap=True))
        ac.add(label(self.t("disclaimer_health"), "faint", wrap=True))
        self.body.addWidget(ac)
        self.body.addStretch(1)

    def _lang(self, sel):
        self.ctx.db.set_setting("lang", sel[0])
        self.ctx.i18n.set_lang(sel[0])
        self.ctx.relanguage()

    def _scale(self, sel):
        self.ctx.db.set_setting("scale", sel[0])
        self.ctx.relanguage()

    def _save_profile(self):
        self.ctx.db.save_profile(name=self.name.text().strip(), age=self.age.value(), height_cm=self.height.value(),
                                 weight_kg=self.weight.value())
        self.ctx.db.set_setting("sex", self.sex.currentData())
        self.ctx.db.set_setting("activity", self.act.currentData())
        self.info(self.t("saved"))

    def _backup(self):
        default = str(backup_dir() / "muscleforge_backup.db")
        path, _ = QFileDialog.getSaveFileName(self, self.t("set_backup_now"), default, "MuscleForge backup (*.db)")
        if path:
            self.ctx.db.backup(path)
            self.info(self.t("set_backup_done"))

    def _restore(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("set_restore"), str(backup_dir()), "MuscleForge backup (*.db)")
        if not path:
            return
        if not confirm(self, self.t("set_restore_confirm"), self.t("ok"), self.t("cancel")):
            return
        try:
            self.ctx.db.restore(Path(path))
        except Exception:
            QMessageBox.warning(self, "MuscleForge", self.t("set_restore_bad"))
            return
        self.ctx.book.reload()
        self.ctx.i18n.set_lang(self.ctx.db.get_setting("lang", "en"))
        self.ctx.relanguage()
        self.info(self.t("set_restore_done"))

    def _open_folder(self):
        folder = str(data_dir())
        try:
            if sys.platform.startswith("win"):
                os.startfile(folder)                           # noqa: S606 - opens Explorer on Windows
            else:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
        except Exception:
            self.info(folder)

    def _wipe(self):
        if not confirm(self, self.t("set_wipe_confirm"), self.t("delete"), self.t("cancel")):
            return
        self.ctx.db.backup(backup_dir() / "before_wipe.db")       # safety copy
        for tbl in WIPE_TABLES:
            self.ctx.db.execute(f"DELETE FROM {tbl}")
        self.ctx.book.reload()
        self.ctx.relanguage()
        self.info(self.t("set_wipe_done"))
