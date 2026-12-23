"""Progress dashboard: completion, frequency, strength, nutrition consistency, sleep, recovery, statistics."""
from collections import Counter
from datetime import date, timedelta
from statistics import mean

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QGridLayout, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView

from data.exercises import BY_ID
from data.gym import GYM_BY_ID
from engines import recovery
from ..charts import BarChart, LineChart, RingChart, HeatStrip
from ..kit import Card, StatTile, label, ChipGroup
from ..theme import C
from .base import Page
from .dashboard import week_start


class ProgressPage(Page):
    title_key = "nav_progress"
    subtitle_key = "prog_sub"

    def build(self):
        self.period = "week"
        self.chips = ChipGroup([("week", self.t("prog_week")), ("month", self.t("prog_month"))], ["week"])
        self.chips.changed.connect(self._period)
        self.body.addWidget(self.chips)

        tiles = QGridLayout()
        tiles.setSpacing(14)
        self.t_work = StatTile(self.t("prog_workouts"), accent=C["purple"])
        self.t_sets = StatTile(self.t("prog_exercises_done"), accent=C["blue"])
        self.t_sleep = StatTile(self.t("prog_avg_sleep"), accent=C["green"])
        self.t_kcal = StatTile(self.t("prog_avg_kcal"), accent=C["amber"])
        for i, w in enumerate((self.t_work, self.t_sets, self.t_sleep, self.t_kcal)):
            tiles.addWidget(w, 0, i)
        self.body.addLayout(tiles)

        row = QHBoxLayout()
        row.setSpacing(14)
        c1 = Card()
        c1.add(label(self.t("prog_completion"), "h2"))
        self.ring = RingChart(size=150)
        c1.lay.addWidget(self.ring, 0, Qt.AlignCenter)
        self.ring_note = label("", "muted", wrap=True, align=Qt.AlignCenter)
        c1.add(self.ring_note)
        row.addWidget(c1, 1)
        c2 = Card()
        c2.add(label(self.t("prog_frequency"), "h2"))
        self.freq = BarChart(height=210)
        self.freq.empty_text = self.t("no_data")
        c2.add(self.freq)
        row.addWidget(c2, 3)
        self.body.addLayout(row)

        c3 = Card()
        r = QHBoxLayout()
        r.addWidget(label(self.t("prog_strength"), "h2"))
        r.addStretch(1)
        self.ex_combo = QComboBox()
        self.ex_combo.currentIndexChanged.connect(lambda _: self._strength())
        r.addWidget(self.ex_combo)
        c3.add_layout(r)
        self.strength = LineChart(height=220)
        self.strength.empty_text = self.t("prog_no_strength")
        c3.add(self.strength)
        self.body.addWidget(c3)

        row2 = QHBoxLayout()
        row2.setSpacing(14)
        c4 = Card()
        c4.add(label(self.t("prog_nutrition"), "h2"))
        self.heat = HeatStrip(height=170)
        self.heat.empty_text = self.t("no_data")
        c4.add(self.heat)
        c4.add(label(self.t("prog_nutrition_note"), "faint", wrap=True))
        row2.addWidget(c4, 1)
        c5 = Card()
        c5.add(label(self.t("prog_sleep"), "h2"))
        self.sleep = BarChart(height=200, color=C["blue"], unit="h")
        self.sleep.empty_text = self.t("no_data")
        c5.add(self.sleep)
        row2.addWidget(c5, 1)
        self.body.addLayout(row2)

        c6 = Card()
        c6.add(label(self.t("prog_recovery"), "h2"))
        self.rec = LineChart(height=210)
        self.rec.empty_text = self.t("no_data")
        c6.add(self.rec)
        self.body.addWidget(c6)

        c7 = Card()
        c7.add(label(self.t("prog_ex_history"), "h2"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([self.t("exercise"), self.t("prog_sessions"), self.t("prog_total_sets"), self.t("prog_last")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setMinimumHeight(260)
        c7.add(self.table)
        self.body.addWidget(c7)
        self.body.addStretch(1)

    def _period(self, sel):
        self.period = sel[0]
        self.refresh()

    def _range(self):
        today = date.today()
        if self.period == "week":
            return week_start(today), today
        return today.replace(day=1), today

    def _lbl(self, d):
        return self.ctx.i18n.fmt_date(d)[5:]

    def refresh(self):
        ctx, t = self.ctx, self.t
        today = date.today()
        start, end = self._range()
        s_iso, e_iso = start.isoformat(), end.isoformat()
        fmt = ctx.n

        days = ctx.workouts_between(start, end)
        planned = [d for d in ctx.planned_days_between(start, end)]
        done_planned = [d for d in planned if d.isoformat() in days]
        sets_row = ctx.db.one("SELECT COALESCE(SUM(sets),0) AS s, COUNT(*) AS n FROM workout_log WHERE day BETWEEN ? AND ?", (s_iso, e_iso))
        sleep = ctx.db.sleep_between(s_iso, e_iso)
        meals = ctx.db.query("SELECT day, food_id, grams FROM meal_log WHERE day BETWEEN ? AND ?", (s_iso, e_iso))
        by_day = {}
        for m in meals:
            by_day.setdefault(m["day"], []).append((m["food_id"], m["grams"]))
        kcals = [ctx.book.totals(v)["kcal"] for v in by_day.values()]
        self.t_work.set(fmt(len(days)), t("prog_planned", n=fmt(len(planned))))
        self.t_sets.set(fmt(sets_row["n"]), t("prog_sets_sub", n=fmt(int(sets_row["s"]))))
        self.t_sleep.set(f"{fmt(mean(r['hours'] for r in sleep), 1)} h" if sleep else "–", t("prog_days_logged", n=fmt(len(sleep))))
        self.t_kcal.set(fmt(int(mean(kcals))) if kcals else "–", t("prog_target_sub", n=fmt(ctx.targets()["kcal"])))

        frac = len(done_planned) / len(planned) if planned else 0.0
        self.ring.set_value(frac, fmt(int(round(frac * 100))) + "%")
        self.ring_note.setText(t("dash_ring_note", done=fmt(len(done_planned)), total=fmt(len(planned))))

        # frequency
        if self.period == "week":
            data = []
            ws = week_start(today)
            for i in range(7, -1, -1):
                s = ws - timedelta(weeks=i)
                data.append((self._lbl(s), len(ctx.workouts_between(s, s + timedelta(days=6)))))
            self.freq.set_data(data, ymax=7)
        else:
            data = []
            d = start
            while d <= end:
                data.append((fmt(d.day), 1 if d.isoformat() in days else 0))
                d += timedelta(days=1)
            self.freq.set_data(data, ymax=1)
        self.freq.num = lambda v: fmt(v)
        self.freq.unit = t("nav_workout")

        self._fill_exercises()
        self._strength()

        # nutrition consistency: last 28 days, value = kcal eaten / target (capped)
        last28 = [today - timedelta(days=i) for i in range(27, -1, -1)]
        rows = ctx.db.query("SELECT day, food_id, grams FROM meal_log WHERE day>=?", (last28[0].isoformat(),))
        per = {}
        for m in rows:
            per.setdefault(m["day"], []).append((m["food_id"], m["grams"]))
        target = ctx.targets()["kcal"]
        cells = [(ctx.i18n.fmt_date(d), min(1.0, ctx.book.totals(per.get(d.isoformat(), []))["kcal"] / target) if per.get(d.isoformat()) else 0.0)
                 for d in last28]
        self.heat.set_cells(cells, start_weekday=last28[0].weekday())

        # sleep (last 14 days)
        s14 = [today - timedelta(days=i) for i in range(13, -1, -1)]
        srows = {r["day"]: r["hours"] for r in ctx.db.sleep_between(s14[0].isoformat(), s14[-1].isoformat())}
        sdata = [(fmt(d.day), srows[d.isoformat()]) for d in s14 if d.isoformat() in srows]
        self.sleep.num = lambda v: fmt(v, 1)
        self.sleep.set_data(sdata, target=recovery.sleep_target(ctx.profile().get("age"))[0], ymax=12)

        # recovery (last 14 days)
        rrows = ctx.db.recovery_between(s14[0].isoformat(), s14[-1].isoformat())
        self.rec.num = lambda v: fmt(v, 1)
        if rrows:
            self.rec.set_series([
                dict(name=t("rec_soreness"), color=C["red"], points=[(fmt(date.fromisoformat(r["day"]).day), r["soreness"]) for r in rrows]),
                dict(name=t("rec_energy"), color=C["green"], points=[(fmt(date.fromisoformat(r["day"]).day), r["energy"]) for r in rrows])],
                ymin=0, ymax=5)
        else:
            self.rec.set_series([])

        # exercise history table
        logs = ctx.db.query("SELECT exercise_id, COUNT(DISTINCT day) AS n, SUM(sets) AS s, MAX(day) AS last FROM workout_log GROUP BY exercise_id ORDER BY n DESC")
        self.table.setRowCount(len(logs))
        for i, r in enumerate(logs):
            e = BY_ID.get(r["exercise_id"])
            vals = [ctx.name(e) if e else r["exercise_id"], fmt(r["n"]), fmt(int(r["s"] or 0)), ctx.i18n.fmt_date(date.fromisoformat(r["last"]))]
            for c, v in enumerate(vals):
                self.table.setItem(i, c, QTableWidgetItem(v))

    def _fill_exercises(self):
        cur = self.ex_combo.currentData()
        ids = [r["exercise_id"] for r in self.ctx.db.query("SELECT DISTINCT exercise_id FROM gym_log ORDER BY exercise_id")]
        self.ex_combo.blockSignals(True)
        self.ex_combo.clear()
        for i in ids:
            e = GYM_BY_ID.get(i)
            self.ex_combo.addItem(self.ctx.name(e) if e else i, i)
        if cur in ids:
            self.ex_combo.setCurrentIndex(ids.index(cur))
        self.ex_combo.blockSignals(False)

    def _strength(self):
        ex = self.ex_combo.currentData()
        pts = [(self._lbl(date.fromisoformat(r["day"])), r["weight_kg"]) for r in self.ctx.db.strength_series(ex)] if ex else []
        self.strength.num = lambda v: self.ctx.n(v, 1)
        self.strength.set_series([dict(name="kg", color=C["purple"], points=pts)] if pts else [])
