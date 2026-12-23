"""Nutrition: 7-day meal planner, daily log, food database (with exclusions and custom foods), targets."""
from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QTabWidget, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QComboBox, QDoubleSpinBox,
                               QDialog, QMenu, QLineEdit, QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView,
                               QAbstractItemView, QCheckBox, QDateEdit)
from PySide6.QtCore import QDate

from data.foods import SLOTS, AVOID
from engines import nutrition
from ..icons import icon
from ..kit import Card, label, button, clear_layout, ChipGroup, confirm
from ..theme import C
from .base import Page

BARS = [("kcal", "nut_kcal", C["amber"], ""), ("protein", "nut_protein", C["purple"], " g"), ("carbs", "nut_carbs", C["blue"], " g"),
        ("fat", "nut_fat", C["pink"], " g"), ("fiber", "nut_fiber", C["green"], " g")]


class FoodPicker(QDialog):
    def __init__(self, ctx, parent=None, default_id=None):
        super().__init__(parent)
        t = ctx.t
        self.ctx = ctx
        self.setWindowTitle(t("nut_add_food"))
        self.setLayoutDirection(Qt.RightToLeft if ctx.i18n.rtl else Qt.LeftToRight)
        self.setMinimumWidth(360)
        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(t("search"))
        self.combo = QComboBox()
        self.grams = QDoubleSpinBox()
        self.grams.setRange(5, 2000)
        self.grams.setSingleStep(5)
        self.grams.setSuffix(" g")
        self.search.textChanged.connect(lambda _: self._fill())
        self.combo.currentIndexChanged.connect(lambda _: self._portion())
        for w in (self.search, label(t("nut_food"), "muted"), self.combo, label(t("nut_amount"), "muted"), self.grams):
            lay.addWidget(w)
        row = QHBoxLayout()
        ok = button(t("save"), "primary")
        ok.clicked.connect(self.accept)
        c = button(t("cancel"))
        c.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(c)
        lay.addLayout(row)
        self._fill(default_id)

    def _fill(self, select=None):
        q = self.search.text().strip().lower()
        self.combo.blockSignals(True)
        self.combo.clear()
        for f in sorted(self.ctx.book.available(), key=lambda f: self.ctx.name(f)):
            if q and q not in f["name_en"].lower() and q not in f["name_fa"]:
                continue
            self.combo.addItem(self.ctx.name(f), f["id"])
        if select:
            self.combo.setCurrentIndex(max(0, self.combo.findData(select)))
        self.combo.blockSignals(False)
        self._portion()

    def _portion(self):
        f = self.ctx.book.get(self.combo.currentData() or "")
        if f:
            self.grams.setValue(f["portion"])

    def values(self):
        return self.combo.currentData(), self.grams.value()


class CustomFoodDialog(QDialog):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        t = ctx.t
        self.setWindowTitle(t("nut_custom_food"))
        self.setLayoutDirection(Qt.RightToLeft if ctx.i18n.rtl else Qt.LeftToRight)
        lay = QVBoxLayout(self)
        self.name_en, self.name_fa = QLineEdit(), QLineEdit()
        self.name_en.setPlaceholderText(t("nut_name_en"))
        self.name_fa.setPlaceholderText(t("nut_name_fa"))
        lay.addWidget(self.name_en)
        lay.addWidget(self.name_fa)
        lay.addWidget(label(t("nut_per100"), "muted"))
        self.vals = {}
        for k, key in (("kcal", "nut_kcal"), ("protein", "nut_protein"), ("carbs", "nut_carbs"), ("fat", "nut_fat"), ("fiber", "nut_fiber")):
            sp = QDoubleSpinBox()
            sp.setRange(0, 1000)
            sp.setDecimals(1)
            lay.addWidget(label(t(key), "muted"))
            lay.addWidget(sp)
            self.vals[k] = sp
        ok = button(t("save"), "primary")
        ok.clicked.connect(self.accept)
        lay.addWidget(ok)


class NutritionPage(Page):
    title_key = "nav_nutrition"
    subtitle_key = "nut_sub"

    def build(self):
        self.day = date.today().weekday()
        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(700)
        self.tab_plan, self.tab_log, self.tab_foods, self.tab_targets = QWidget(), QWidget(), QWidget(), QWidget()
        for w, k in ((self.tab_plan, "nut_tab_plan"), (self.tab_log, "nut_tab_log"), (self.tab_foods, "nut_tab_foods"),
                     (self.tab_targets, "nut_tab_targets")):
            self.tabs.addTab(w, self.t(k))
        self.body.addWidget(self.tabs)
        self._build_plan()
        self._build_log()
        self._build_foods()
        self._build_targets()
        self.tabs.currentChanged.connect(lambda _: self.refresh())

    # ---------------- shared ----------------
    def _bars_card(self, title_key):
        card = Card()
        card.add(label(self.t(title_key), "h2"))
        bars = {}
        for key, tkey, color, unit in BARS:
            row = QHBoxLayout()
            name = label(self.t(tkey), "muted")
            name.setMinimumWidth(110)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setTextVisible(False)
            val = label("", "faint")
            val.setMinimumWidth(130)
            row.addWidget(name)
            row.addWidget(bar, 1)
            row.addWidget(val)
            card.add_layout(row)
            bars[key] = (bar, val, unit)
        micro = label("", "faint", wrap=True)
        card.add(micro)
        return card, bars, micro

    def _update_bars(self, bars, micro, totals):
        tg = self.ctx.targets()
        for key, (bar, val, unit) in bars.items():
            have, want = totals.get(key, 0.0), tg[key]
            bar.setValue(int(min(100, 100 * have / want)) if want else 0)
            val.setText(f"{self.ctx.n(int(round(have)))} / {self.ctx.n(want)}{unit or ' ' + self.t('nut_kcal_unit')}")
        micro.setText(f"{self.t('nut_micro')}: {self.t('nut_calcium')} {self.ctx.n(int(round(totals.get('calcium', 0))))} mg · "
                      f"{self.t('nut_iron')} {self.ctx.n(totals.get('iron', 0), 1)} mg")

    # ---------------- planner ----------------
    def _build_plan(self):
        lay = QVBoxLayout(self.tab_plan)
        lay.setSpacing(12)
        bar = Card()
        row = QHBoxLayout()
        self.day_chips = ChipGroup([(str(i), n) for i, n in enumerate(self.ctx.i18n.weekday_names())], [str(self.day)])
        self.day_chips.changed.connect(lambda sel: self._pick_day(int(sel[0])))
        row.addWidget(self.day_chips)
        bar.add_layout(row)
        r2 = QHBoxLayout()
        bg = button(self.t("nut_regenerate"), icon=icon("replay"))
        bg.clicked.connect(self._regenerate)
        bl = button(self.t("nut_log_day"), "primary", icon("check", "#FFFFFF"))
        bl.clicked.connect(self._log_plan_day)
        r2.addWidget(bg)
        r2.addWidget(bl)
        r2.addStretch(1)
        bar.add_layout(r2)
        lay.addWidget(bar)
        self.totals_card, self.plan_bars, self.plan_micro = self._bars_card("nut_day_totals")
        lay.addWidget(self.totals_card)
        self.slots_box = QVBoxLayout()
        self.slots_box.setSpacing(10)
        lay.addLayout(self.slots_box)
        lay.addStretch(1)

    def _pick_day(self, d):
        self.day = d
        self._fill_plan()

    def _regenerate(self):
        if confirm(self, self.t("nut_regen_confirm"), self.t("ok"), self.t("cancel")):
            nutrition.save_plan(self.ctx.db, nutrition.generate_week(self.ctx.book, self.ctx.targets()["kcal"],
                                                                      start_variant=date.today().toordinal() % 7))
            self._fill_plan()

    def _log_plan_day(self):
        plan = nutrition.load_plan(self.ctx.db)
        today = date.today().isoformat()
        for slot in SLOTS:
            for fid, g in plan[self.day][slot]:
                self.ctx.db.log_meal(slot, fid, g, today)
        self.info(self.t("saved"))

    def _fill_plan(self):
        plan = nutrition.load_plan(self.ctx.db)
        self.day_chips.set_selected([str(self.day)])
        self._update_bars(self.plan_bars, self.plan_micro, nutrition.day_totals(self.ctx.book, plan, self.day))
        clear_layout(self.slots_box)
        for slot in SLOTS:
            card = Card()
            head = QHBoxLayout()
            head.addWidget(label(self.t("slot_" + slot), "h2"))
            kc = self.ctx.book.totals(plan[self.day][slot])["kcal"]
            head.addWidget(label(f"{self.ctx.n(int(round(kc)))} {self.t('nut_kcal_unit')}", "faint"))
            head.addStretch(1)
            ba = button(self.t("add"), "ghost", icon("plus", "#A855F7"))
            ba.clicked.connect(lambda _=False, s=slot: self._add_food(s))
            head.addWidget(ba)
            card.add_layout(head)
            if not plan[self.day][slot]:
                card.add(label(self.t("nut_empty_slot"), "faint"))
            for fid, grams in plan[self.day][slot]:
                f = self.ctx.book.get(fid)
                if not f:
                    continue
                line = QHBoxLayout()
                line.addWidget(label(self.ctx.name(f)), 1)
                sp = QDoubleSpinBox()
                sp.setRange(5, 2000)
                sp.setSingleStep(5)
                sp.setSuffix(" g")
                sp.setValue(grams)
                sp.setDecimals(0)
                sp.editingFinished.connect(lambda s=slot, i=fid, w=sp: self._set_grams(s, i, w.value()))
                line.addWidget(sp)
                bs = button("", "ghost", icon("swap", "#38BDF8"), tip=self.t("nut_swap"))
                bs.clicked.connect(lambda _=False, s=slot, i=fid, g=grams, w=bs: self._swap(s, i, g, w))
                bd = button("", "ghost", icon("trash", "#F87171"), tip=self.t("delete"))
                bd.clicked.connect(lambda _=False, s=slot, i=fid: self._remove(s, i))
                line.addWidget(bs)
                line.addWidget(bd)
                card.add_layout(line)
            self.slots_box.addWidget(card)

    def _set_grams(self, slot, fid, grams):
        self.ctx.db.set_meal_plan_item(self.day, slot, fid, grams)
        self._fill_plan()

    def _remove(self, slot, fid):
        self.ctx.db.remove_meal_plan_item(self.day, slot, fid)
        self._fill_plan()

    def _add_food(self, slot):
        dlg = FoodPicker(self.ctx, self)
        if dlg.exec():
            fid, g = dlg.values()
            if fid:
                self.ctx.db.set_meal_plan_item(self.day, slot, fid, g)
                self._fill_plan()

    def _swap(self, slot, fid, grams, anchor):
        menu = QMenu(self)
        for f in self.ctx.book.substitutes(fid)[:12]:
            g = self.ctx.book.grams_for_same_energy(fid, grams, f["id"])
            act = menu.addAction(f"{self.ctx.name(f)}  ({self.ctx.n(g)} g)")
            act.triggered.connect(lambda _=False, nf=f["id"], ng=g: self._do_swap(slot, fid, nf, ng))
        menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))

    def _do_swap(self, slot, old, new, grams):
        self.ctx.db.remove_meal_plan_item(self.day, slot, old)
        self.ctx.db.set_meal_plan_item(self.day, slot, new, max(5, grams))
        self._fill_plan()

    # ---------------- daily log ----------------
    def _build_log(self):
        lay = QVBoxLayout(self.tab_log)
        lay.setSpacing(12)
        bar = Card()
        row = QHBoxLayout()
        self.log_date = QDateEdit(QDate.currentDate())
        self.log_date.setCalendarPopup(True)
        self.log_date.dateChanged.connect(lambda _: self._fill_log())
        row.addWidget(label(self.t("date"), "muted"))
        row.addWidget(self.log_date)
        row.addStretch(1)
        bar.add_layout(row)
        lay.addWidget(bar)
        self.log_card, self.log_bars, self.log_micro = self._bars_card("nut_eaten")
        lay.addWidget(self.log_card)
        self.log_box = QVBoxLayout()
        self.log_box.setSpacing(10)
        lay.addLayout(self.log_box)
        lay.addStretch(1)

    def _log_day(self):
        return self.log_date.date().toPython().isoformat()

    def _fill_log(self):
        day = self._log_day()
        rows = self.ctx.db.meals_on(day)
        self._update_bars(self.log_bars, self.log_micro, self.ctx.book.totals([(r["food_id"], r["grams"]) for r in rows]))
        clear_layout(self.log_box)
        for slot in SLOTS:
            card = Card()
            head = QHBoxLayout()
            head.addWidget(label(self.t("slot_" + slot), "h2"))
            head.addStretch(1)
            ba = button(self.t("add"), "ghost", icon("plus", "#A855F7"))
            ba.clicked.connect(lambda _=False, s=slot: self._log_add(s))
            head.addWidget(ba)
            card.add_layout(head)
            items = [r for r in rows if r["slot"] == slot]
            if not items:
                card.add(label(self.t("nut_empty_slot"), "faint"))
            for r in items:
                f = self.ctx.book.get(r["food_id"])
                line = QHBoxLayout()
                line.addWidget(label(self.ctx.name(f) if f else r["food_id"]), 1)
                sp = QDoubleSpinBox()
                sp.setRange(5, 2000)
                sp.setSingleStep(5)
                sp.setDecimals(0)
                sp.setSuffix(" g")
                sp.setValue(r["grams"])
                sp.editingFinished.connect(lambda rid=r["id"], w=sp: (self.ctx.db.update_meal_log(rid, w.value()), self._fill_log()))
                bd = button("", "ghost", icon("trash", "#F87171"))
                bd.clicked.connect(lambda _=False, rid=r["id"]: (self.ctx.db.delete("meal_log", rid), self._fill_log()))
                line.addWidget(sp)
                line.addWidget(bd)
                card.add_layout(line)
            self.log_box.addWidget(card)

    def _log_add(self, slot):
        dlg = FoodPicker(self.ctx, self)
        if dlg.exec():
            fid, g = dlg.values()
            if fid:
                self.ctx.db.log_meal(slot, fid, g, self._log_day())
                self._fill_log()

    # ---------------- foods ----------------
    def _build_foods(self):
        lay = QVBoxLayout(self.tab_foods)
        lay.setSpacing(12)
        card = Card()
        row = QHBoxLayout()
        row.addWidget(label(self.t("nut_food_db"), "h2"))
        row.addStretch(1)
        ba = button(self.t("nut_custom_food"), "primary", icon("plus", "#FFFFFF"))
        ba.clicked.connect(self._add_custom)
        row.addWidget(ba)
        card.add_layout(row)
        card.add(label(self.t("nut_food_hint"), "muted", wrap=True))
        self.food_table = QTableWidget(0, 9)
        self.food_table.setHorizontalHeaderLabels([self.t("nut_food"), self.t("nut_kcal"), self.t("nut_protein"), self.t("nut_carbs"),
                                                   self.t("nut_fat"), self.t("nut_fiber"), self.t("nut_calcium"), self.t("nut_iron"),
                                                   self.t("nut_use")])
        self.food_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.food_table.verticalHeader().setVisible(False)
        self.food_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.food_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.food_table.setMinimumHeight(520)
        card.add(self.food_table)
        card.add(label(self.t("nut_per100_note"), "faint", wrap=True))
        lay.addWidget(card)
        av = Card()
        av.add(label(self.t("nut_avoid"), "h2"))
        av.add(label(self.t("nut_avoid_note"), "muted", wrap=True))
        av.add(label("  ·  ".join(fa if self.ctx.i18n.lang == "fa" else en for en, fa in AVOID), wrap=True))
        lay.addWidget(av)
        lay.addStretch(1)

    def _fill_foods(self):
        foods = sorted(self.ctx.book.foods.values(), key=lambda f: self.ctx.name(f))
        self.food_table.setRowCount(len(foods))
        for i, f in enumerate(foods):
            vals = [self.ctx.name(f), self.ctx.n(f["kcal"]), self.ctx.n(f["protein"], 1), self.ctx.n(f["carbs"], 1), self.ctx.n(f["fat"], 1),
                    self.ctx.n(f["fiber"], 1), self.ctx.n(f.get("calcium", 0)), self.ctx.n(f.get("iron", 0), 1)]
            for c, v in enumerate(vals):
                self.food_table.setItem(i, c, QTableWidgetItem(v))
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(8, 0, 8, 0)
            chk = QCheckBox()
            chk.setChecked(f["id"] not in self.ctx.book.excluded)
            chk.toggled.connect(lambda on, fid=f["id"]: self._toggle_food(fid, on))
            hl.addWidget(chk)
            if f.get("custom"):
                bd = button("", "ghost", icon("trash", "#F87171"))
                bd.clicked.connect(lambda _=False, fid=f["id"]: self._del_custom(fid))
                hl.addWidget(bd)
            self.food_table.setCellWidget(i, 8, w)
            self.food_table.setRowHeight(i, 40)

    def _toggle_food(self, fid, use):
        self.ctx.book.set_excluded(fid, not use)

    def _add_custom(self):
        dlg = CustomFoodDialog(self.ctx, self)
        if dlg.exec():
            en, fa = dlg.name_en.text().strip(), dlg.name_fa.text().strip()
            if not (en or fa):
                return
            fid = "custom_" + str(abs(hash(en + fa)) % 10 ** 8)
            v = {k: sp.value() for k, sp in dlg.vals.items()}
            self.ctx.db.add_custom_food(fid, en or fa, fa or en, v["kcal"], v["protein"], v["carbs"], v["fat"], v["fiber"])
            self.ctx.book.reload()
            self._fill_foods()

    def _del_custom(self, fid):
        if confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete_custom_food(fid)
            self.ctx.book.reload()
            self._fill_foods()

    # ---------------- targets ----------------
    def _build_targets(self):
        lay = QVBoxLayout(self.tab_targets)
        lay.setSpacing(12)
        self.targets_card = Card(hot=True)
        lay.addWidget(self.targets_card)
        lay.addStretch(1)

    def _fill_targets(self):
        c = self.targets_card
        clear_layout(c.lay)
        tg = self.ctx.targets()
        c.add(label(self.t("nut_targets"), "h2"))
        c.add(label(self.t("nut_targets_note"), "muted", wrap=True))
        grid = QGridLayout()
        for i, (key, tkey, color, unit) in enumerate(BARS):
            grid.addWidget(label(self.t(tkey), "muted"), i, 0)
            grid.addWidget(label(f"{self.ctx.n(tg[key])}{unit or ' ' + self.t('nut_kcal_unit')}", "h3"), i, 1)
        grid.addWidget(label(self.t("nut_maintenance"), "muted"), len(BARS), 0)
        grid.addWidget(label(f"{self.ctx.n(tg['maintenance'])} {self.t('nut_kcal_unit')}", "h3"), len(BARS), 1)
        c.add_layout(grid)
        c.add(label(self.t("nut_no_deficit"), "faint", wrap=True))
        c.add(label(self.t("disclaimer_health"), "faint", wrap=True))

    def refresh(self):
        self.ctx.book.reload()
        self.ctx.ensure_meal_plan()
        self._fill_plan()
        self._fill_log()
        self._fill_foods()
        self._fill_targets()
