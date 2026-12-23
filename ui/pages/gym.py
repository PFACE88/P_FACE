"""Gym training: plans (weekly calendar), live session with rest timer, library, history and PRs."""
from datetime import date

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QTabWidget, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QComboBox, QSpinBox,
                               QDoubleSpinBox, QDialog, QInputDialog, QMenu, QListWidget, QListWidgetItem, QLineEdit,
                               QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView)

from data.gym import GYM_EXERCISES, GYM_BY_ID, MUSCLE_GROUPS, TEMPLATES, substitutes
from ..charts import LineChart
from ..icons import icon
from ..kit import Card, label, button, clear_layout, ChipGroup, confirm
from ..theme import C
from .base import Page


class ExercisePicker(QDialog):
    """Pick a gym exercise + sets + reps (used for add / edit / swap)."""

    def __init__(self, ctx, parent=None, ex_id=None, sets=3, reps=10):
        super().__init__(parent)
        self.ctx = ctx
        t = ctx.t
        self.setWindowTitle(t("gym_pick"))
        self.setLayoutDirection(Qt.RightToLeft if ctx.i18n.rtl else Qt.LeftToRight)
        self.setMinimumWidth(380)
        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        self.group = QComboBox()
        for g in MUSCLE_GROUPS:
            self.group.addItem(t("mg_" + g), g)
        self.ex = QComboBox()
        self.sets, self.reps = QSpinBox(), QSpinBox()
        self.sets.setRange(1, 10)
        self.reps.setRange(1, 50)
        self.sets.setValue(sets)
        self.reps.setValue(reps)
        for w, k in ((self.group, "gym_group"), (self.ex, "exercise"), (self.sets, "sets"), (self.reps, "reps")):
            lay.addWidget(label(t(k), "muted"))
            lay.addWidget(w)
        self.group.currentIndexChanged.connect(lambda _=0: self._fill())
        if ex_id in GYM_BY_ID:
            self.group.setCurrentIndex(max(0, self.group.findData(GYM_BY_ID[ex_id]["group"])))
        self._fill()
        if ex_id in GYM_BY_ID:
            self.ex.setCurrentIndex(max(0, self.ex.findData(ex_id)))
        row = QHBoxLayout()
        ok = button(t("save"), "primary")
        ok.clicked.connect(self.accept)
        cancel = button(t("cancel"))
        cancel.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(cancel)
        lay.addLayout(row)

    def _fill(self):
        self.ex.clear()
        for e in GYM_EXERCISES:
            if e["group"] == self.group.currentData():
                self.ex.addItem(self.ctx.name(e), e["id"])

    def result_values(self):
        return self.ex.currentData(), self.sets.value(), self.reps.value()


class GymPage(Page):
    title_key = "nav_gym"
    subtitle_key = "gym_sub"

    def build(self):
        self.rest_left = 0
        self.rest_timer = QTimer(self)
        self.rest_timer.setInterval(1000)
        self.rest_timer.timeout.connect(self._rest_tick)
        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(640)
        self.tab_plan, self.tab_session = QWidget(), QWidget()
        self.tab_lib, self.tab_hist = QWidget(), QWidget()
        for w, k in ((self.tab_plan, "gym_tab_plan"), (self.tab_session, "gym_tab_session"),
                     (self.tab_lib, "gym_tab_lib"), (self.tab_hist, "gym_tab_hist")):
            self.tabs.addTab(w, self.t(k))
        self.body.addWidget(self.tabs)
        self._build_plan()
        self._build_session()
        self._build_library()
        self._build_history()
        self.tabs.currentChanged.connect(lambda _: self.refresh())

    # ===================== PLAN =====================
    def _plan_names(self):
        return sorted({r["name"] for r in self.ctx.db.gym_plans()})

    def _build_plan(self):
        lay = QVBoxLayout(self.tab_plan)
        lay.setSpacing(12)
        bar = Card()
        row = QHBoxLayout()
        self.plan_combo = QComboBox()
        self.plan_combo.setMinimumWidth(220)
        self.plan_combo.currentIndexChanged.connect(lambda _: self._fill_plan())
        b_new = button(self.t("gym_new_plan"), "primary", icon("plus", "#FFFFFF"))
        b_new.clicked.connect(self._new_plan)
        self.tpl_combo = QComboBox()
        for k in TEMPLATES:
            self.tpl_combo.addItem(self.t(k), k)
        b_tpl = button(self.t("gym_load_template"))
        b_tpl.clicked.connect(self._load_template)
        b_del = button(self.t("gym_delete_plan"), "danger", icon("trash", "#F87171"))
        b_del.clicked.connect(self._delete_plan)
        for w in (label(self.t("gym_plan"), "muted"), self.plan_combo, b_new, self.tpl_combo, b_tpl, None, b_del):
            row.addWidget(w) if w is not None else row.addStretch(1)
        bar.add_layout(row)
        lay.addWidget(bar)
        self.cal = QGridLayout()
        self.cal.setSpacing(10)
        lay.addLayout(self.cal)
        lay.addStretch(1)

    def _new_plan(self):
        name, ok = QInputDialog.getText(self, self.t("gym_new_plan"), self.t("gym_plan_name"))
        name = name.strip()
        if ok and name:
            if name in self._all_plan_names():
                return self.info(self.t("gym_exists"))
            self.ctx.db.set_setting("gym_empty_plans", ",".join(sorted(set(self._empty_plans() + [name]))))
            self.refresh(select=name)

    def _empty_plans(self):
        return [x for x in self.ctx.db.get_setting("gym_empty_plans", "").split(",") if x]

    def _all_plan_names(self):
        return sorted(set(self._plan_names()) | set(self._empty_plans()))

    def _load_template(self):
        key = self.tpl_combo.currentData()
        name = self.t(key)
        if name in self._plan_names() and not confirm(self, self.t("gym_overwrite"), self.t("ok"), self.t("cancel")):
            return
        self.ctx.db.delete_gym_plan(name)
        for wd, items in TEMPLATES[key].items():
            for ex, sets, reps in items:
                self.ctx.db.add_gym_plan_item(name, wd, ex, sets, reps)
        self.refresh(select=name)

    def _delete_plan(self):
        name = self.plan_combo.currentData()
        if name and confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete_gym_plan(name)
            self.ctx.db.set_setting("gym_empty_plans", ",".join(n for n in self._empty_plans() if n != name))
            self.refresh()

    def _fill_plan(self):
        clear_layout(self.cal)
        name = self.plan_combo.currentData()
        if not name:
            self.cal.addWidget(label(self.t("gym_no_plan"), "muted", wrap=True), 0, 0)
            return
        rows = [r for r in self.ctx.db.gym_plans() if r["name"] == name]
        for wd, wname in enumerate(self.ctx.i18n.weekday_names()):
            card = Card(hot=(wd == date.today().weekday()))
            card.add(label(wname, "h3"))
            day_rows = [r for r in rows if r["weekday"] == wd]
            if not day_rows:
                card.add(label(self.t("rest"), "faint"))
            for r in day_rows:
                ex = GYM_BY_ID[r["exercise_id"]]
                card.add(label(self.ctx.name(ex), wrap=True))
                line = QHBoxLayout()
                line.addWidget(label(f"{self.ctx.n(r['sets'])} × {self.ctx.n(r['reps'])}", "faint"))
                line.addStretch(1)
                be = button("", "ghost", icon("edit", "#8F9BC4"), tip=self.t("edit"))
                be.clicked.connect(lambda _=False, rr=r: self._edit_item(rr))
                bs = button("", "ghost", icon("swap", "#38BDF8"), tip=self.t("gym_substitute"))
                bs.clicked.connect(lambda _=False, rr=r, w=bs: self._swap_menu(rr, w))
                bd = button("", "ghost", icon("trash", "#F87171"), tip=self.t("delete"))
                bd.clicked.connect(lambda _=False, rid=r["id"]: self._del_item(rid))
                for w in (be, bs, bd):
                    line.addWidget(w)
                card.add_layout(line)
            add = button(self.t("add"), "ghost", icon("plus", "#A855F7"))
            add.clicked.connect(lambda _=False, d=wd: self._add_item(d))
            card.add(add)
            self.cal.addWidget(card, wd // 4, wd % 4)

    def _add_item(self, wd):
        name = self.plan_combo.currentData()
        dlg = ExercisePicker(self.ctx, self)
        if name and dlg.exec():
            ex, sets, reps = dlg.result_values()
            self.ctx.db.add_gym_plan_item(name, wd, ex, sets, reps)
            self._fill_plan()

    def _edit_item(self, r):
        dlg = ExercisePicker(self.ctx, self, r["exercise_id"], r["sets"], r["reps"])
        if dlg.exec():
            ex, sets, reps = dlg.result_values()
            self.ctx.db.update_gym_plan_item(r["id"], exercise_id=ex, sets=sets, reps=reps)
            self._fill_plan()

    def _swap_menu(self, r, anchor):
        menu = QMenu(self)
        for sid in substitutes(r["exercise_id"])[:10]:
            act = menu.addAction(self.ctx.name(GYM_BY_ID[sid]))
            act.triggered.connect(lambda _=False, s=sid: (self.ctx.db.update_gym_plan_item(r["id"], exercise_id=s), self._fill_plan()))
        menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))

    def _del_item(self, rid):
        self.ctx.db.delete("gym_plan", rid)
        self._fill_plan()

    # ===================== SESSION =====================
    def _build_session(self):
        lay = QVBoxLayout(self.tab_session)
        lay.setSpacing(12)
        bar = Card()
        row = QHBoxLayout()
        self.s_plan = QComboBox()
        self.s_day = QComboBox()
        for i, n in enumerate(self.ctx.i18n.weekday_names()):
            self.s_day.addItem(n, i)
        self.s_day.setCurrentIndex(date.today().weekday())
        self.s_plan.currentIndexChanged.connect(lambda _: self._fill_session())
        self.s_day.currentIndexChanged.connect(lambda _: self._fill_session())
        row.addWidget(label(self.t("gym_plan"), "muted"))
        row.addWidget(self.s_plan)
        row.addWidget(self.s_day)
        row.addStretch(1)
        bar.add_layout(row)
        lay.addWidget(bar)
        # rest timer
        rt = Card(hot=True)
        r = QHBoxLayout()
        r.addWidget(label(self.t("gym_rest_timer"), "h2"))
        self.rest_lbl = label("00:00", "big")
        r.addWidget(self.rest_lbl)
        r.addStretch(1)
        for secs in (60, 90, 120, 180):
            b = button(f"{self.ctx.n(secs)}s", chip=False)
            b.clicked.connect(lambda _=False, s=secs: self._start_rest(s))
            r.addWidget(b)
        bs = button(self.t("stop"), "ghost")
        bs.clicked.connect(self._stop_rest)
        r.addWidget(bs)
        rt.add_layout(r)
        lay.addWidget(rt)
        self.sess_box = QVBoxLayout()
        self.sess_box.setSpacing(10)
        lay.addLayout(self.sess_box)
        lay.addStretch(1)

    def _fill_session(self):
        clear_layout(self.sess_box)
        name, wd = self.s_plan.currentData(), self.s_day.currentData()
        rows = [r for r in self.ctx.db.gym_plans() if r["name"] == name and r["weekday"] == wd]
        if not rows:
            self.sess_box.addWidget(label(self.t("gym_nothing_today"), "muted", wrap=True))
            return
        today = date.today().isoformat()
        for r in rows:
            ex = GYM_BY_ID[r["exercise_id"]]
            card = Card()
            top = QHBoxLayout()
            top.addWidget(label(self.ctx.name(ex), "h2"))
            top.addStretch(1)
            pr = {p["exercise_id"]: p for p in self.ctx.db.personal_records()}.get(ex["id"])
            if pr:
                top.addWidget(label(f"{self.t('gym_pr')}: {self.ctx.n(pr['weight_kg'], 1)} kg × {self.ctx.n(pr['reps'])}", "chipHot"))
            card.add_layout(top)
            card.add(label(self.ctx.i18n.pick(ex, "how"), "muted", wrap=True))
            logged = self.ctx.db.query("SELECT * FROM gym_log WHERE day=? AND exercise_id=? ORDER BY set_no", (today, ex["id"]))
            last = self.ctx.db.query("SELECT weight_kg, reps FROM gym_log WHERE exercise_id=? ORDER BY day DESC, id DESC LIMIT 1", (ex["id"],))
            for i in range(1, r["sets"] + 1):
                line = QHBoxLayout()
                line.addWidget(label(f"{self.t('set')} {self.ctx.n(i)}", "h3"))
                w = QDoubleSpinBox()
                w.setRange(0, 500)
                w.setDecimals(1)
                w.setSingleStep(2.5)
                w.setSuffix(" kg")
                rp = QSpinBox()
                rp.setRange(0, 100)
                done = next((l for l in logged if l["set_no"] == i), None)
                w.setValue(done["weight_kg"] if done else (last[0]["weight_kg"] if last else 0))
                rp.setValue(done["reps"] if done else r["reps"])
                line.addWidget(w)
                line.addWidget(rp)
                line.addWidget(label(self.t("reps"), "faint"))
                line.addStretch(1)
                if done:
                    line.addWidget(label("✓", "h3"))
                    bd = button("", "ghost", icon("trash", "#F87171"))
                    bd.clicked.connect(lambda _=False, rid=done["id"]: (self.ctx.db.delete("gym_log", rid), self._fill_session()))
                    line.addWidget(bd)
                else:
                    bl = button(self.t("gym_log_set"), "primary", icon("check", "#FFFFFF"))
                    bl.clicked.connect(lambda _=False, e=ex["id"], n=i, ww=w, rr=rp: self._log_set(e, n, ww.value(), rr.value()))
                    line.addWidget(bl)
                card.add_layout(line)
            self.sess_box.addWidget(card)

    def _log_set(self, ex_id, n, weight, reps):
        self.ctx.db.log_gym_set(ex_id, n, reps, weight)
        self._start_rest(90)
        self._fill_session()

    def _start_rest(self, secs):
        self.rest_left = secs
        self.rest_lbl.setText(f"{secs // 60:02d}:{secs % 60:02d}")
        self.rest_timer.start()

    def _stop_rest(self):
        self.rest_timer.stop()
        self.rest_left = 0
        self.rest_lbl.setText("00:00")

    def _rest_tick(self):
        self.rest_left -= 1
        s = max(0, self.rest_left)
        self.rest_lbl.setText(f"{s // 60:02d}:{s % 60:02d}")
        if self.rest_left <= 0:
            self.rest_timer.stop()
            self.info(self.t("gym_rest_over"))

    # ===================== LIBRARY =====================
    def _build_library(self):
        lay = QHBoxLayout(self.tab_lib)
        lay.setSpacing(14)
        left = Card()
        left.setFixedWidth(330)
        self.lib_group_combo = QComboBox()
        self.lib_group_combo.addItem(self.t("filter_all"), "all")
        for g in MUSCLE_GROUPS:
            self.lib_group_combo.addItem(self.t("mg_" + g), g)
        self.lib_group_combo.currentIndexChanged.connect(lambda _: self._fill_lib())
        self.lib_search = QLineEdit()
        self.lib_search.setPlaceholderText(self.t("search"))
        self.lib_search.textChanged.connect(lambda _: self._fill_lib())
        self.lib_list = QListWidget()
        self.lib_list.setMinimumHeight(440)
        self.lib_list.currentItemChanged.connect(lambda cur, _p: self._lib_pick(cur))
        for w in (self.lib_group_combo, self.lib_search, self.lib_list):
            left.add(w)
        lay.addWidget(left)
        self.lib_detail = Card(hot=True)
        lay.addWidget(self.lib_detail, 1)
        self._fill_lib()

    def _fill_lib(self):
        g = self.lib_group_combo.currentData()
        q = self.lib_search.text().strip().lower()
        self.lib_list.blockSignals(True)
        self.lib_list.clear()
        for e in GYM_EXERCISES:
            if g != "all" and e["group"] != g:
                continue
            if q and q not in e["name_en"].lower() and q not in e["name_fa"]:
                continue
            it = QListWidgetItem(self.ctx.name(e))
            it.setData(Qt.UserRole, e["id"])
            self.lib_list.addItem(it)
        self.lib_list.blockSignals(False)
        if self.lib_list.count():
            self.lib_list.setCurrentRow(0)
            self._lib_pick(self.lib_list.item(0))

    def _lib_pick(self, item):
        clear_layout(self.lib_detail.lay)
        if item is None:
            return
        e = GYM_BY_ID[item.data(Qt.UserRole)]
        d = self.lib_detail
        d.add(label(self.ctx.name(e), "h1", wrap=True))
        row = QHBoxLayout()
        row.addWidget(label(self.t("mg_" + e["group"]), "chipHot"))
        row.addWidget(label(self.t("eq_" + e["equipment"]), "chipBlue"))
        row.addStretch(1)
        d.add_layout(row)
        d.add(label(self.ctx.i18n.pick(e, "how"), wrap=True))
        demo = button(self.t("gym_view_3d"), "primary", icon("cube", "#FFFFFF"))
        demo.clicked.connect(lambda _=False, i=e["id"]: self.ctx.navigate("simulator", ex_id=i))
        d.add(demo)
        d.add(label(self.t("gym_safety"), "faint", wrap=True))
        d.add(label(self.t("gym_substitutes"), "h3"))
        for sid in substitutes(e["id"])[:6]:
            d.add(label("•  " + self.ctx.name(GYM_BY_ID[sid])))
        add = button(self.t("gym_add_to_plan"), "primary", icon("plus", "#FFFFFF"))
        add.clicked.connect(lambda: self._lib_add(e["id"]))
        d.add(add)
        d.lay.addStretch(1)

    def _lib_add(self, ex_id):
        names = self._all_plan_names()
        if not names:
            return self.info(self.t("gym_no_plan"))
        name, ok = QInputDialog.getItem(self, self.t("gym_plan"), self.t("gym_plan"), names, 0, False)
        if not ok:
            return
        days = self.ctx.i18n.weekday_names()
        day, ok = QInputDialog.getItem(self, self.t("gym_plan"), self.t("weekday"), days, 0, False)
        if ok:
            self.ctx.db.add_gym_plan_item(name, days.index(day), ex_id, 3, 10)
            self.ctx.db.set_setting("gym_empty_plans", ",".join(n for n in self._empty_plans() if n != name))
            self.info(self.t("saved"))

    # ===================== HISTORY =====================
    def _build_history(self):
        lay = QVBoxLayout(self.tab_hist)
        lay.setSpacing(12)
        pr = Card()
        pr.add(label(self.t("gym_prs"), "h2"))
        self.pr_table = QTableWidget(0, 4)
        self.pr_table.setHorizontalHeaderLabels([self.t("exercise"), self.t("weight"), self.t("reps"), self.t("date")])
        self._style_table(self.pr_table, 200)
        pr.add(self.pr_table)
        lay.addWidget(pr)
        prog = Card()
        row = QHBoxLayout()
        row.addWidget(label(self.t("gym_progress"), "h2"))
        self.prog_combo = QComboBox()
        self.prog_combo.currentIndexChanged.connect(lambda _: self._fill_prog())
        row.addStretch(1)
        row.addWidget(self.prog_combo)
        prog.add_layout(row)
        self.prog_chart = LineChart(height=200)
        self.prog_chart.empty_text = self.t("no_data")
        prog.add(self.prog_chart)
        lay.addWidget(prog)
        hist = Card()
        hist.add(label(self.t("gym_history"), "h2"))
        self.hist_table = QTableWidget(0, 6)
        self.hist_table.setHorizontalHeaderLabels([self.t("date"), self.t("exercise"), self.t("set"), self.t("weight"), self.t("reps"), ""])
        self._style_table(self.hist_table, 300)
        hist.add(self.hist_table)
        lay.addWidget(hist)

    @staticmethod
    def _style_table(tbl, h):
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tbl.setSelectionMode(QAbstractItemView.NoSelection)
        tbl.setMinimumHeight(h)

    def _fill_history(self):
        prs = self.ctx.db.personal_records()
        self.pr_table.setRowCount(len(prs))
        for i, p in enumerate(prs):
            ex = GYM_BY_ID.get(p["exercise_id"])
            vals = [self.ctx.name(ex) if ex else p["exercise_id"], f"{self.ctx.n(p['weight_kg'], 1)} kg", self.ctx.n(p["reps"] or 0),
                    self.ctx.i18n.fmt_date(date.fromisoformat(p["day"]))]
            for c, v in enumerate(vals):
                self.pr_table.setItem(i, c, QTableWidgetItem(v))
        cur = self.prog_combo.currentData()
        self.prog_combo.blockSignals(True)
        self.prog_combo.clear()
        for p in prs:
            ex = GYM_BY_ID.get(p["exercise_id"])
            self.prog_combo.addItem(self.ctx.name(ex) if ex else p["exercise_id"], p["exercise_id"])
        if cur:
            self.prog_combo.setCurrentIndex(max(0, self.prog_combo.findData(cur)))
        self.prog_combo.blockSignals(False)
        self._fill_prog()
        rows = self.ctx.db.query("SELECT * FROM gym_log ORDER BY day DESC, id DESC LIMIT 80")
        self.hist_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            ex = GYM_BY_ID.get(r["exercise_id"])
            vals = [self.ctx.i18n.fmt_date(date.fromisoformat(r["day"])), self.ctx.name(ex) if ex else r["exercise_id"],
                    self.ctx.n(r["set_no"] or 0), f"{self.ctx.n(r['weight_kg'] or 0, 1)} kg", self.ctx.n(r["reps"] or 0)]
            for c, v in enumerate(vals):
                self.hist_table.setItem(i, c, QTableWidgetItem(v))
            w = QWidget()
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            be = button("", "ghost", icon("edit", "#8F9BC4"))
            be.clicked.connect(lambda _=False, rr=r: self._edit_set(rr))
            bd = button("", "ghost", icon("trash", "#F87171"))
            bd.clicked.connect(lambda _=False, rid=r["id"]: self._del_set(rid))
            hl.addWidget(be)
            hl.addWidget(bd)
            self.hist_table.setCellWidget(i, 5, w)
            self.hist_table.setRowHeight(i, 44)

    def _fill_prog(self):
        ex = self.prog_combo.currentData()
        pts = [(self.ctx.i18n.fmt_date(date.fromisoformat(r["day"]))[5:], r["weight_kg"]) for r in self.ctx.db.strength_series(ex)] if ex else []
        self.prog_chart.num = lambda v: self.ctx.n(v, 1)
        self.prog_chart.set_series([dict(name="kg", color=C["purple"], points=pts)] if pts else [])

    def _edit_set(self, r):
        dlg = QDialog(self)
        dlg.setWindowTitle(self.t("edit"))
        dlg.setLayoutDirection(Qt.RightToLeft if self.ctx.i18n.rtl else Qt.LeftToRight)
        lay = QVBoxLayout(dlg)
        w = QDoubleSpinBox()
        w.setRange(0, 500)
        w.setDecimals(1)
        w.setValue(r["weight_kg"] or 0)
        rp = QSpinBox()
        rp.setRange(0, 100)
        rp.setValue(r["reps"] or 0)
        lay.addWidget(label(self.t("weight"), "muted"))
        lay.addWidget(w)
        lay.addWidget(label(self.t("reps"), "muted"))
        lay.addWidget(rp)
        ok = button(self.t("save"), "primary")
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok)
        if dlg.exec():
            self.ctx.db.update_gym_log(r["id"], rp.value(), w.value())
            self._fill_history()

    def _del_set(self, rid):
        if confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete("gym_log", rid)
            self._fill_history()

    # ===================== refresh =====================
    def refresh(self, select=None):
        names = self._all_plan_names()
        for combo in (self.plan_combo, self.s_plan):
            cur = select or combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for n in names:
                combo.addItem(n, n)
            if cur in names:
                combo.setCurrentIndex(names.index(cur))
            combo.blockSignals(False)
        self._fill_plan()
        self._fill_session()
        self._fill_history()
