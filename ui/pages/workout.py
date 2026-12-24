"""Home workout page: level, goals, schedule editor, today's session, guided player, history."""
from datetime import date, timedelta

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QGridLayout, QComboBox, QDialog, QWidget, QTableWidget,
                               QTableWidgetItem, QHeaderView, QSpinBox, QAbstractItemView, QProgressBar)

from data.exercises import EXERCISES, BY_ID, LEVELS, GOALS
from engines import workout
from ..icons import icon
from ..kit import Card, label, button, clear_layout, ChipGroup, WrapChips, confirm
from ..theme import C
from ..viewer_widget import ViewerWidget
from .base import Page

FOCUS = ["full_body", "upper", "lower", "core", "flexibility"]


def amount_text(ctx, s):
    """'3 × 12' or '3 × 30 s' (+ per side)."""
    unit = ctx.t("unit_sec") if s["kind"] == "secs" else ctx.t("unit_reps")
    txt = f"{ctx.n(s['sets'])} × {ctx.n(s['amount'])} {unit}"
    if s["per_side"]:
        txt += f" ({ctx.t('each_side')})"
    return txt


class WorkoutPlayer(QDialog):
    """Guided workout: 3D demo, set counter, work/rest timers; logs completed exercises."""

    def __init__(self, ctx, session, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.t = ctx.t
        self.session = session
        self.idx, self.set_no = 0, 1
        self.resting = False
        self.remaining = 0
        self.done_ids = []
        self.setWindowTitle(self.t("wk_player_title"))
        self.resize(980, 640)
        self.setLayoutDirection(Qt.RightToLeft if ctx.i18n.rtl else Qt.LeftToRight)
        root = QHBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(16)
        self.viewer = ViewerWidget()
        vc = Card()
        vc.lay.setContentsMargins(6, 6, 6, 6)
        vc.add(self.viewer)
        root.addWidget(vc, 3)
        side = QVBoxLayout()
        side.setSpacing(12)
        root.addLayout(side, 2)
        self.lbl_progress = label("", "muted")
        self.bar = QProgressBar()
        self.bar.setRange(0, max(1, len(session)))
        self.lbl_name = label("", "h1", wrap=True)
        self.lbl_target = label("", "big")
        self.lbl_set = label("", "muted")
        self.lbl_timer = label("", "big")
        self.lbl_tip = label("", "muted", wrap=True)
        for w in (self.lbl_progress, self.bar, self.lbl_name, self.lbl_target, self.lbl_set, self.lbl_timer, self.lbl_tip):
            side.addWidget(w)
        side.addStretch(1)
        self.btn_done = button(self.t("wk_set_done"), "primary", icon("check", "#FFFFFF"))
        self.btn_done.clicked.connect(self._set_done)
        self.btn_skip = button(self.t("wk_skip"), "ghost")
        self.btn_skip.clicked.connect(self._skip)
        self.btn_close = button(self.t("wk_finish"), "danger")
        self.btn_close.clicked.connect(self._finish)
        side.addWidget(self.btn_done)
        row = QHBoxLayout()
        row.addWidget(self.btn_skip)
        row.addWidget(self.btn_close)
        side.addLayout(row)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self._load()

    def _cur(self):
        return self.session[self.idx]

    def _load(self):
        if self.idx >= len(self.session):
            return self._finish(auto=True)
        s = self._cur()
        e = BY_ID[s["ex"]]
        self.resting = False
        self.timer.stop()
        self.viewer.figure = self.ctx.db.get_setting("sex", "male")
        self.viewer.set_exercise(s["ex"], {k: self.t(k) for k in ("g_straight_line", "g_knee_toe", "g_neck_neutral")})
        self.lbl_progress.setText(f"{self.t('exercise')} {self.ctx.n(self.idx + 1)} / {self.ctx.n(len(self.session))}   ·   {self.t('sec_' + s['section'])}")
        self.bar.setValue(self.idx)
        self.lbl_name.setText(self.ctx.name(e))
        unit = self.t("unit_sec") if s["kind"] == "secs" else self.t("unit_reps")
        self.lbl_target.setText(f"{self.ctx.n(s['amount'])} {unit}" + (f" {self.t('each_side')}" if s["per_side"] else ""))
        self.lbl_set.setText(f"{self.t('set')} {self.ctx.n(self.set_no)} / {self.ctx.n(s['sets'])}")
        self.lbl_timer.setText("")
        self.lbl_tip.setText(e["steps_" + self.ctx.i18n.lang][0])
        self.btn_done.setText(self.t("wk_set_done"))
        if s["kind"] == "secs":                      # timed hold: offer a countdown
            self.remaining = s["amount"] * (2 if s["per_side"] else 1)
            self.lbl_timer.setText(self._fmt(self.remaining))
            self.btn_done.setText(self.t("wk_start_timer"))
            self._timed_started = False

    @staticmethod
    def _fmt(sec):
        return f"{sec // 60:02d}:{sec % 60:02d}"

    def _set_done(self):
        s = self._cur()
        if self.resting:                             # skip the rest
            return self._next_set()
        if s["kind"] == "secs" and not getattr(self, "_timed_started", False):
            self._timed_started = True
            self.btn_done.setText(self.t("wk_set_done"))
            self.timer.start()
            return
        self.timer.stop()
        self._timed_started = False
        self._start_rest()

    def _start_rest(self):
        s = self._cur()
        if self.set_no >= s["sets"]:
            self.done_ids.append((s["ex"], s["sets"], s["amount"], s["kind"]))
            self.idx += 1
            self.set_no = 1
            return self._load()
        self.resting = True
        self.remaining = s["rest"]
        self.lbl_set.setText(self.t("wk_rest"))
        self.lbl_timer.setText(self._fmt(self.remaining))
        self.btn_done.setText(self.t("wk_skip_rest"))
        self.timer.start()

    def _next_set(self):
        self.timer.stop()
        self.resting = False
        self.set_no += 1
        self._load()

    def _tick(self):
        self.remaining -= 1
        self.lbl_timer.setText(self._fmt(max(0, self.remaining)))
        if self.remaining <= 0:
            self.timer.stop()
            if self.resting:
                self._next_set()
            else:
                self._timed_started = False
                self._start_rest()

    def _skip(self):
        self.timer.stop()
        self.idx += 1
        self.set_no = 1
        self._load()

    def _finish(self, auto=False):
        self.timer.stop()
        for ex_id, sets, amount, kind in self.done_ids:
            self.ctx.db.log_workout(ex_id, sets, reps=amount if kind == "reps" else 0, seconds=amount if kind == "secs" else 0)
        n = len(self.done_ids)
        self.done_ids = []
        self.viewer.set_playing(False)
        self.accept()
        self.ctx.toast(self.t("wk_logged", n=self.ctx.n(n)))


class WorkoutPage(Page):
    title_key = "nav_workout"
    subtitle_key = "wk_sub"

    def build(self):
        # --- level + goals
        top = Card()
        top.add(label(self.t("wk_level"), "h2"))
        self.level_chips = ChipGroup([(lv, self.t("lv_" + str(i))) for i, lv in enumerate(LEVELS)], [self.ctx.level()])
        self.level_chips.changed.connect(self._level_changed)
        top.add(self.level_chips)
        top.add(label(self.t("wk_goals"), "h2"))
        self.goal_chips = WrapChips([(g, self.t("goal_" + g)) for g in GOALS], self.ctx.goals(), multi=True, cols=4)
        self.goal_chips.changed.connect(self._goals_changed)
        top.add(self.goal_chips)
        self.level_note = label("", "muted", wrap=True)
        top.add(self.level_note)
        self.body.addWidget(top)

        # --- schedule editor
        sc = Card()
        sc.add(label(self.t("wk_schedule"), "h2"))
        sc.add(label(self.t("wk_schedule_hint"), "muted", wrap=True))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.day_kind, self.day_focus = {}, {}
        for d, name in enumerate(self.ctx.i18n.weekday_names()):
            grid.addWidget(label(name, "h3", align=Qt.AlignCenter), 0, d)
            kind = QComboBox()
            kind.addItem(self.t("kind_workout"), "workout")
            kind.addItem(self.t("kind_rest"), "rest")
            kind.currentIndexChanged.connect(lambda _=0, dd=d: self._schedule_edited(dd))
            focus = QComboBox()
            for f in FOCUS:
                focus.addItem(self.t("focus_" + f), f)
            focus.currentIndexChanged.connect(lambda _=0, dd=d: self._schedule_edited(dd))
            grid.addWidget(kind, 1, d)
            grid.addWidget(focus, 2, d)
            self.day_kind[d], self.day_focus[d] = kind, focus
        sc.add_layout(grid)
        self.sched_warn = label("", "warn", wrap=True)
        sc.add(self.sched_warn)
        row = QHBoxLayout()
        b = button(self.t("wk_reset_schedule"), "ghost")
        b.clicked.connect(self._reset_schedule)
        row.addWidget(b)
        row.addStretch(1)
        sc.add_layout(row)
        self.body.addWidget(sc)

        # --- today's session
        self.session_card = Card(hot=True)
        self.body.addWidget(self.session_card)

        # --- history
        hc = Card()
        hc.add(label(self.t("wk_history"), "h2"))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([self.t("date"), self.t("exercise"), self.t("sets"), self.t("reps"), self.t("seconds"), ""])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setMinimumHeight(260)
        hc.add(self.table)
        self.body.addWidget(hc)
        self.body.addStretch(1)
        self._loading = False

    # ---------- profile ----------
    def _level_changed(self, sel):
        self.ctx.db.save_profile(level=sel[0])
        self.ctx.reset_schedule_to_default()
        self.refresh()
        self.info(self.t("saved"))

    def _goals_changed(self, sel):
        self.ctx.db.save_profile(goals=",".join(sel))
        self.refresh()
        self.info(self.t("saved"))

    # ---------- schedule ----------
    def _schedule_edited(self, d):
        if self._loading:
            return
        kind = self.day_kind[d].currentData()
        self.ctx.db.set_schedule_day(d, kind, self.day_focus[d].currentData())
        self.day_focus[d].setEnabled(kind == "workout")
        self._show_warnings()
        self._fill_session()

    def _reset_schedule(self):
        self.ctx.reset_schedule_to_default()
        self.refresh()

    def _show_warnings(self):
        sched = self.ctx.schedule()
        self.sched_warn.setText("\n".join("⚠ " + self.t(k) for k in workout.validate_schedule(sched)))

    # ---------- session ----------
    def _fill_session(self):
        clear_layout(self.session_card.lay)
        today = date.today()
        kind, session = self.ctx.session_for(today)
        self.session_card.add(label(self.t("wk_today"), "h2"))
        if kind != "workout" or not session:
            self.session_card.add(label(self.t("wk_rest_day"), "muted", wrap=True))
            return
        minutes = workout.estimate_minutes(session)
        week = self.ctx.week_index()
        deload = any(s["deload"] for s in session)
        self.session_card.add(label(f"{self.t('focus_' + (self.ctx.schedule()[today.weekday()][1] or 'full_body'))}  ·  "
                                    f"~{self.ctx.n(minutes)} {self.t('unit_min')}  ·  {self.t('week')} {self.ctx.n(week + 1)}"
                                    + (f"  ·  {self.t('wk_deload')}" if deload else ""), "muted"))
        done_today = {r["exercise_id"] for r in self.ctx.db.query("SELECT exercise_id FROM workout_log WHERE day=?", (today.isoformat(),))}
        for s in session:
            e = BY_ID[s["ex"]]
            row = QHBoxLayout()
            tick = label("✓" if s["ex"] in done_today else "○", "h3")
            tick.setStyleSheet(f"color:{C['green'] if s['ex'] in done_today else C['faint']};")
            row.addWidget(tick)
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(label(self.ctx.name(e), "h3"))
            col.addWidget(label(f"{amount_text(self.ctx, s)}  ·  {self.t('rest')} {self.ctx.n(s['rest'])} {self.t('unit_sec')}  ·  "
                                f"{self.t('sec_' + s['section'])}", "muted"))
            row.addLayout(col, 1)
            b3 = button(self.t("watch_3d"), "ghost", icon("cube", "#8F9BC4"))
            b3.clicked.connect(lambda _=False, x=s["ex"]: self.ctx.navigate("simulator", ex_id=x))
            row.addWidget(b3)
            bi = button(self.t("details"), "ghost")
            bi.clicked.connect(lambda _=False, x=s["ex"]: self._details(x))
            row.addWidget(bi)
            bl = button(self.t("log_done"), "ghost", icon("check", "#34D399"))
            bl.clicked.connect(lambda _=False, ss=s: self._log_one(ss))
            row.addWidget(bl)
            self.session_card.add_layout(row)
        row = QHBoxLayout()
        go = button(self.t("wk_start"), "primary", icon("play", "#FFFFFF"))
        go.clicked.connect(lambda: self._start(session))
        row.addWidget(go)
        row.addStretch(1)
        self.session_card.add_layout(row)

    def _log_one(self, s):
        self.ctx.db.log_workout(s["ex"], s["sets"], reps=s["amount"] if s["kind"] == "reps" else 0,
                                seconds=s["amount"] if s["kind"] == "secs" else 0)
        self.info(self.t("saved"))
        self.refresh()

    def _start(self, session):
        dlg = WorkoutPlayer(self.ctx, session, self)
        dlg.exec()
        self.refresh()

    def _details(self, ex_id):
        e = BY_ID[ex_id]
        lang = self.ctx.i18n.lang
        dlg = QDialog(self)
        dlg.setWindowTitle(self.ctx.name(e))
        dlg.setLayoutDirection(Qt.RightToLeft if self.ctx.i18n.rtl else Qt.LeftToRight)
        dlg.resize(520, 560)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(8)
        lay.addWidget(label(self.ctx.name(e), "h1", wrap=True))
        lay.addWidget(label(", ".join(self.t("m_" + m) for m in e["muscles"]), "muted", wrap=True))
        lay.addWidget(label(self.t("steps"), "h3"))
        lay.addWidget(label("\n".join(f"{self.ctx.n(i + 1)}. {s}" for i, s in enumerate(e["steps_" + lang])), wrap=True))
        lay.addWidget(label(self.t("mistakes"), "h3"))
        lay.addWidget(label("\n".join("• " + s for s in e["mistakes_" + lang]), wrap=True))
        lay.addWidget(label(self.t("variations"), "h3"))
        lay.addWidget(label(f"▼ {self.t('easier')}: {e['easier_' + lang]}\n▲ {self.t('harder')}: {e['harder_' + lang]}", wrap=True))
        lay.addStretch(1)
        row = QHBoxLayout()
        b = button(self.t("watch_3d"), "primary", icon("cube", "#FFFFFF"))
        b.clicked.connect(lambda: (dlg.accept(), self.ctx.navigate("simulator", ex_id=ex_id)))
        c = button(self.t("close"))
        c.clicked.connect(dlg.accept)
        row.addWidget(b)
        row.addStretch(1)
        row.addWidget(c)
        lay.addLayout(row)
        dlg.exec()

    # ---------- history ----------
    def _fill_history(self):
        rows = self.ctx.db.query("SELECT * FROM workout_log ORDER BY day DESC, id DESC LIMIT 60")
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            e = BY_ID.get(row["exercise_id"])
            vals = [self.ctx.i18n.fmt_date(date.fromisoformat(row["day"])), self.ctx.name(e) if e else row["exercise_id"],
                    self.ctx.n(row["sets"] or 0), self.ctx.n(row["reps"] or 0), self.ctx.n(row["seconds"] or 0)]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setFlags(Qt.ItemIsEnabled)
                self.table.setItem(r, c, it)
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            be = button("", "ghost", icon("edit", "#8F9BC4"))
            be.clicked.connect(lambda _=False, rr=row: self._edit_log(rr))
            bd = button("", "ghost", icon("trash", "#F87171"))
            bd.clicked.connect(lambda _=False, rid=row["id"]: self._delete_log(rid))
            lay.addWidget(be)
            lay.addWidget(bd)
            self.table.setCellWidget(r, 5, w)
            self.table.setRowHeight(r, 44)

    def _edit_log(self, row):
        dlg = QDialog(self)
        dlg.setWindowTitle(self.t("edit"))
        dlg.setLayoutDirection(Qt.RightToLeft if self.ctx.i18n.rtl else Qt.LeftToRight)
        lay = QVBoxLayout(dlg)
        sets, reps, secs = QSpinBox(), QSpinBox(), QSpinBox()
        for sp, v, lab in ((sets, row["sets"], "sets"), (reps, row["reps"], "reps"), (secs, row["seconds"], "seconds")):
            sp.setRange(0, 999)
            sp.setValue(int(v or 0))
            lay.addWidget(label(self.t(lab), "muted"))
            lay.addWidget(sp)
        ok = button(self.t("save"), "primary")
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok)
        if dlg.exec():
            self.ctx.db.update_workout_log(row["id"], sets=sets.value(), reps=reps.value(), seconds=secs.value())
            self.refresh()

    def _delete_log(self, rid):
        if confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete("workout_log", rid)
            self.refresh()

    # ---------- refresh ----------
    def refresh(self):
        self._loading = True
        self.level_chips.set_selected([self.ctx.level()])
        lv = LEVELS.index(self.ctx.level())
        self.level_note.setText(self.t("wk_level_note_" + str(lv)))
        sched = self.ctx.schedule()
        for d in range(7):
            kind, focus = sched.get(d, ("rest", ""))
            self.day_kind[d].setCurrentIndex(0 if kind == "workout" else 1)
            fi = self.day_focus[d].findData(focus or "full_body")
            self.day_focus[d].setCurrentIndex(max(0, fi))
            self.day_focus[d].setEnabled(kind == "workout")
        self._loading = False
        self._show_warnings()
        self._fill_session()
        self._fill_history()
