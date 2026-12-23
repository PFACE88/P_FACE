"""Sleep and recovery: logging, rest-day scheduling, fatigue notes, educational tips."""
from datetime import date, timedelta

from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QDoubleSpinBox, QDateEdit, QLineEdit, QSlider, QTextEdit,
                               QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QWidget)

from engines import recovery, workout
from ..icons import icon
from ..kit import Card, label, button, clear_layout, confirm
from ..theme import C
from .base import Page


def _slider(lo, hi, val):
    s = QSlider(Qt.Horizontal)
    s.setRange(lo, hi)
    s.setValue(val)
    return s


class RecoveryPage(Page):
    title_key = "nav_recovery"
    subtitle_key = "rec_sub"

    def build(self):
        # ---------- sleep form ----------
        sc = Card()
        sc.add(label(self.t("rec_sleep"), "h2"))
        row = QHBoxLayout()
        self.s_date = QDateEdit(QDate.currentDate())
        self.s_date.setCalendarPopup(True)
        self.s_date.dateChanged.connect(lambda _: self._load_sleep())
        self.s_hours = QDoubleSpinBox()
        self.s_hours.setRange(0.5, 24)
        self.s_hours.setSingleStep(0.25)
        self.s_hours.setDecimals(2)
        self.s_hours.setValue(8.0)
        self.s_hours.setSuffix(" h")
        for w, k in ((self.s_date, "date"), (self.s_hours, "rec_hours")):
            col = QVBoxLayout()
            col.addWidget(label(self.t(k), "muted"))
            col.addWidget(w)
            row.addLayout(col)
        row.addStretch(1)
        sc.add_layout(row)
        self.s_quality = _slider(1, 5, 3)
        self.s_q_lbl = label("", "muted")
        self.s_quality.valueChanged.connect(lambda v: self.s_q_lbl.setText(self.ctx.n(v) + " / " + self.ctx.n(5)))
        self.s_q_lbl.setText(self.ctx.n(3) + " / " + self.ctx.n(5))
        sc.add(label(self.t("rec_quality"), "muted"))
        r = QHBoxLayout()
        r.addWidget(self.s_quality)
        r.addWidget(self.s_q_lbl)
        sc.add_layout(r)
        self.s_note = QLineEdit()
        self.s_note.setPlaceholderText(self.t("rec_note"))
        sc.add(self.s_note)
        r = QHBoxLayout()
        b = button(self.t("save"), "primary", icon("save", "#FFFFFF"))
        b.clicked.connect(self._save_sleep)
        self.s_del = button(self.t("delete"), "danger", icon("trash", "#F87171"))
        self.s_del.clicked.connect(self._delete_sleep)
        r.addWidget(b)
        r.addWidget(self.s_del)
        r.addStretch(1)
        sc.add_layout(r)
        self.sleep_goal = label("", "faint", wrap=True)
        sc.add(self.sleep_goal)
        self.body.addWidget(sc)

        # ---------- recovery form ----------
        rc = Card()
        rc.add(label(self.t("rec_recovery"), "h2"))
        self.r_date = QDateEdit(QDate.currentDate())
        self.r_date.setCalendarPopup(True)
        self.r_date.dateChanged.connect(lambda _: self._load_recovery())
        rc.add(label(self.t("date"), "muted"))
        rc.add(self.r_date)
        self.r_sore, self.r_energy = _slider(1, 5, 1), _slider(1, 5, 3)
        for w, k in ((self.r_sore, "rec_soreness"), (self.r_energy, "rec_energy")):
            rc.add(label(self.t(k) + "  (1–5)" if not self.ctx.i18n.rtl else self.t(k) + "  (۱–۵)", "muted"))
            rc.add(w)
        self.r_fatigue = QTextEdit()
        self.r_fatigue.setPlaceholderText(self.t("rec_fatigue_note"))
        self.r_fatigue.setFixedHeight(70)
        self.r_activity = QLineEdit()
        self.r_activity.setPlaceholderText(self.t("rec_activity"))
        rc.add(self.r_fatigue)
        rc.add(self.r_activity)
        r = QHBoxLayout()
        b = button(self.t("save"), "primary", icon("save", "#FFFFFF"))
        b.clicked.connect(self._save_recovery)
        self.r_del = button(self.t("delete"), "danger", icon("trash", "#F87171"))
        self.r_del.clicked.connect(self._delete_recovery)
        r.addWidget(b)
        r.addWidget(self.r_del)
        r.addStretch(1)
        rc.add_layout(r)
        self.body.addWidget(rc)

        # ---------- rest day scheduling ----------
        self.rest_card = Card()
        self.body.addWidget(self.rest_card)

        # ---------- tips ----------
        self.tips_card = Card(hot=True)
        self.body.addWidget(self.tips_card)

        # ---------- history ----------
        hc = Card()
        hc.add(label(self.t("rec_history"), "h2"))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([self.t("date"), self.t("rec_hours"), self.t("rec_quality"), self.t("rec_soreness"),
                                              self.t("rec_energy"), self.t("rec_note")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setMinimumHeight(280)
        self.table.cellDoubleClicked.connect(self._open_row)
        hc.add(self.table)
        hc.add(label(self.t("rec_history_hint"), "faint"))
        self.body.addWidget(hc)
        self.body.addStretch(1)
        self._rows = []

    # ---------- sleep ----------
    def _sday(self):
        return self.s_date.date().toPython().isoformat()

    def _rday(self):
        return self.r_date.date().toPython().isoformat()

    def _load_sleep(self):
        r = self.ctx.db.one("SELECT * FROM sleep_log WHERE day=?", (self._sday(),))
        if r:
            self.s_hours.setValue(r["hours"])
            self.s_quality.setValue(r["quality"] or 3)
            self.s_note.setText(r["note"] or "")
        else:
            self.s_note.clear()
        self.s_del.setEnabled(bool(r))

    def _save_sleep(self):
        try:
            self.ctx.db.save_sleep(self._sday(), self.s_hours.value(), self.s_quality.value(), self.s_note.text().strip())
        except ValueError:
            return self.info(self.t("invalid"))
        self.info(self.t("saved"))
        self.refresh()

    def _delete_sleep(self):
        if confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete_sleep(self._sday())
            self.refresh()

    # ---------- recovery ----------
    def _load_recovery(self):
        r = self.ctx.db.one("SELECT * FROM recovery_log WHERE day=?", (self._rday(),))
        if r:
            self.r_sore.setValue(r["soreness"] or 1)
            self.r_energy.setValue(r["energy"] or 3)
            self.r_fatigue.setPlainText(r["fatigue_note"] or "")
            self.r_activity.setText(r["activity"] or "")
        else:
            self.r_fatigue.clear()
            self.r_activity.clear()
        self.r_del.setEnabled(bool(r))

    def _save_recovery(self):
        self.ctx.db.save_recovery(self._rday(), self.r_sore.value(), self.r_energy.value(),
                                  self.r_fatigue.toPlainText().strip(), self.r_activity.text().strip())
        self.info(self.t("saved"))
        self.refresh()

    def _delete_recovery(self):
        if confirm(self, self.t("confirm_delete"), self.t("delete"), self.t("cancel")):
            self.ctx.db.delete_recovery(self._rday())
            self.refresh()

    # ---------- rest days ----------
    def _fill_rest(self):
        clear_layout(self.rest_card.lay)
        c = self.rest_card
        c.add(label(self.t("rec_rest_days"), "h2"))
        c.add(label(self.t("rec_rest_hint"), "muted", wrap=True))
        sched = self.ctx.schedule()
        row = QHBoxLayout()
        for d, name in enumerate(self.ctx.i18n.weekday_names()):
            b = button(name, chip=True)
            b.setChecked(sched[d][0] == "rest")
            b.clicked.connect(lambda checked, dd=d: self._toggle_rest(dd, checked))
            row.addWidget(b)
        row.addStretch(1)
        c.add_layout(row)
        warns = workout.validate_schedule(self.ctx.schedule())
        c.add(label("\n".join("⚠ " + self.t(w) for w in warns), "warn", wrap=True))

    def _toggle_rest(self, d, rest):
        kind, focus = self.ctx.schedule()[d]
        self.ctx.db.set_schedule_day(d, "rest" if rest else "workout", focus or "full_body")
        self._fill_rest()

    # ---------- history / tips ----------
    def _open_row(self, row, _col):
        if 0 <= row < len(self._rows):
            d = QDate.fromString(self._rows[row], Qt.ISODate)
            self.s_date.setDate(d)
            self.r_date.setDate(d)

    def refresh(self):
        today = date.today()
        age = self.ctx.profile().get("age")
        lo, hi = recovery.sleep_target(age)
        self.sleep_goal.setText(self.t("rec_goal", lo=self.ctx.n(lo), hi=self.ctx.n(hi)))
        self._load_sleep()
        self._load_recovery()
        self._fill_rest()
        w_start = (today - timedelta(days=6)).isoformat()
        sleep7 = self.ctx.db.sleep_between(w_start, today.isoformat())
        rec7 = self.ctx.db.recovery_between(w_start, today.isoformat())
        n_work = len(self.ctx.workouts_between(today - timedelta(days=6), today))
        clear_layout(self.tips_card.lay)
        self.tips_card.add(label(self.t("rec_tips"), "h2"))
        for key in recovery.suggestions(age, sleep7, rec7, n_work):
            self.tips_card.add(label("•  " + self.t(key), wrap=True))
        self.tips_card.add(label(self.t("disclaimer_health"), "faint", wrap=True))
        start = (today - timedelta(days=59)).isoformat()
        sl = {r["day"]: r for r in self.ctx.db.sleep_between(start, today.isoformat())}
        rc = {r["day"]: r for r in self.ctx.db.recovery_between(start, today.isoformat())}
        days = sorted(set(sl) | set(rc), reverse=True)
        self._rows = days
        self.table.setRowCount(len(days))
        for i, d in enumerate(days):
            s, r = sl.get(d), rc.get(d)
            vals = [self.ctx.i18n.fmt_date(date.fromisoformat(d)),
                    self.ctx.n(s["hours"], 1) if s else "–", self.ctx.n(s["quality"]) if s else "–",
                    self.ctx.n(r["soreness"]) if r else "–", self.ctx.n(r["energy"]) if r else "–",
                    ((r["fatigue_note"] if r else "") or (s["note"] if s else "") or "")]
            for c, v in enumerate(vals):
                self.table.setItem(i, c, QTableWidgetItem(v))
