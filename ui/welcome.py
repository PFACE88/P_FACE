"""First-run welcome / profile setup screen."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox,
                               QScrollArea, QFrame)

from core.i18n import LANGS
from data.exercises import LEVELS, GOALS
from engines import nutrition
from .kit import Card, label, button, ChipGroup, WrapChips
from .theme import C


class WelcomeScreen(QWidget):
    def __init__(self, ctx, on_done, parent=None):
        super().__init__(parent)
        self.ctx, self.on_done = ctx, on_done
        self.t = ctx.t
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        outer.addWidget(sc)
        holder = QWidget()
        sc.setWidget(holder)
        wrap = QHBoxLayout(holder)
        wrap.addStretch(1)
        col = QVBoxLayout()
        col.setSpacing(14)
        wrap.addLayout(col, 3)
        wrap.addStretch(1)
        col.addSpacing(30)
        title = label("MuscleForge", "h1")
        title.setStyleSheet(f"font-size:44px; font-weight:800; color:{C['purple']};")
        col.addWidget(title)
        col.addWidget(label(self.t("welcome_title"), "h2"))
        col.addWidget(label(self.t("welcome_sub"), "muted", wrap=True))

        card = Card(hot=True, glow=True)
        self.lang = ChipGroup(list(LANGS.items()), [ctx.i18n.lang])
        self.lang.changed.connect(self._lang)
        card.add(label(self.t("set_language"), "h3"))
        card.add(self.lang)
        self.name = QLineEdit(ctx.profile().get("name") or "")
        self.age, self.height, self.weight = QSpinBox(), QSpinBox(), QDoubleSpinBox()
        self.age.setRange(8, 90)
        self.age.setValue(int(ctx.profile().get("age") or 16))
        self.height.setRange(100, 230)
        self.height.setValue(int(ctx.profile().get("height_cm") or 165))
        self.height.setSuffix(" cm")
        self.weight.setRange(25, 200)
        self.weight.setDecimals(1)
        self.weight.setValue(float(ctx.profile().get("weight_kg") or 55))
        self.weight.setSuffix(" kg")
        self.sex = QComboBox()
        self.sex.addItem(self.t("sex_male"), "male")
        self.sex.addItem(self.t("sex_female"), "female")
        self.act = QComboBox()
        for k in ("light", "moderate", "active"):
            self.act.addItem(self.t("act_" + k), k)
        self.act.setCurrentIndex(1)
        for w, k in ((self.name, "welcome_name"), (self.age, "welcome_age"), (self.height, "welcome_height"),
                     (self.weight, "welcome_weight"), (self.sex, "welcome_sex"), (self.act, "welcome_activity")):
            card.add(label(self.t(k), "muted"))
            card.add(w)
        card.add(label(self.t("wk_level"), "h3"))
        self.level = ChipGroup([(lv, self.t("lv_" + str(i))) for i, lv in enumerate(LEVELS)], [ctx.level()])
        card.add(self.level)
        card.add(label(self.t("wk_goals"), "h3"))
        self.goals = WrapChips([(g, self.t("goal_" + g)) for g in GOALS], ctx.goals(), multi=True, cols=3)
        card.add(self.goals)
        card.add(label(self.t("welcome_safety"), "faint", wrap=True))
        go = button(self.t("welcome_start"), "primary")
        go.setMinimumHeight(46)
        go.clicked.connect(self._go)
        card.add(go)
        col.addWidget(card)
        col.addSpacing(30)

    def _lang(self, sel):
        self.ctx.db.set_setting("lang", sel[0])
        self.ctx.i18n.set_lang(sel[0])
        self.ctx.relanguage(welcome=True, keep=self._values())

    def _values(self):
        return dict(name=self.name.text().strip(), age=self.age.value(), height_cm=self.height.value(), weight_kg=self.weight.value(),
                    level=self.level.selected()[0], goals=",".join(self.goals.selected()))

    def _go(self):
        db = self.ctx.db
        db.save_profile(**self._values())
        db.set_setting("sex", self.sex.currentData())
        db.set_setting("activity", self.act.currentData())
        db.set_setting("onboarded", "1")
        self.ctx.start_date()
        self.ctx.reset_schedule_to_default()
        nutrition.save_plan(db, nutrition.generate_week(self.ctx.book, self.ctx.targets()["kcal"]))
        self.on_done()
