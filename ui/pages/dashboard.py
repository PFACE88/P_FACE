"""Dashboard: today's plan, key stats, weekly completion."""
from datetime import date, timedelta
from statistics import mean

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QGridLayout

from data.exercises import BY_ID
from engines import recovery, workout
from ..charts import RingChart, BarChart
from ..icons import icon
from ..kit import Card, StatTile, label, button, clear_layout
from ..theme import C
from .base import Page


def week_start(d: date):
    return d - timedelta(days=d.weekday())


class DashboardPage(Page):
    def build(self):
        self.hello = label("", "h1")
        self.today_lbl = label("", "muted")
        self.body.addWidget(self.hello)
        self.body.addWidget(self.today_lbl)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.tile_streak = StatTile(self.t("dash_streak"), accent=C["amber"])
        self.tile_week = StatTile(self.t("dash_week"), accent=C["purple"])
        self.tile_sleep = StatTile(self.t("dash_sleep"), accent=C["blue"])
        self.tile_food = StatTile(self.t("dash_nutrition"), accent=C["green"])
        for i, w in enumerate((self.tile_streak, self.tile_week, self.tile_sleep, self.tile_food)):
            grid.addWidget(w, 0, i)
        self.body.addLayout(grid)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.today_card = Card(hot=True, glow=True)
        row.addWidget(self.today_card, 3)
        ring_card = Card()
        ring_card.add(label(self.t("dash_week_completion"), "h2"))
        self.ring = RingChart(size=150)
        ring_card.lay.addWidget(self.ring, 0, Qt.AlignCenter)
        self.ring_note = label("", "muted", wrap=True, align=Qt.AlignCenter)
        ring_card.add(self.ring_note)
        row.addWidget(ring_card, 2)
        self.body.addLayout(row)

        row2 = QHBoxLayout()
        row2.setSpacing(14)
        freq = Card()
        freq.add(label(self.t("dash_frequency"), "h2"))
        self.bars = BarChart(height=200)
        self.bars.empty_text = self.t("no_data")
        self.bars.unit = self.t("nav_workout")
        freq.add(self.bars)
        row2.addWidget(freq, 3)
        self.tip_card = Card()
        row2.addWidget(self.tip_card, 2)
        self.body.addLayout(row2)
        self.body.addStretch(1)

    def refresh(self):
        ctx, t = self.ctx, self.t
        today = date.today()
        name = (ctx.profile().get("name") or "").strip()
        self.hello.setText(t("dash_hello_name", name=name) if name else t("dash_hello"))
        self.today_lbl.setText(f"{ctx.i18n.weekday_names()[today.weekday()]}  ·  {ctx.i18n.fmt_date(today)}")

        # ---- tiles
        ws = week_start(today)
        planned = ctx.planned_days_between(ws, ws + timedelta(days=6))
        done_days = ctx.workouts_between(ws, ws + timedelta(days=6))
        done_planned = [d for d in planned if d.isoformat() in done_days]
        self.tile_streak.set(ctx.n(ctx.streak()), t("dash_streak_sub"))
        self.tile_week.set(f"{ctx.n(len(done_days))}/{ctx.n(len(planned))}", t("dash_week_sub"))
        sleep = ctx.db.sleep_between((today - timedelta(days=6)).isoformat(), today.isoformat())
        self.tile_sleep.set(f"{ctx.n(mean(r['hours'] for r in sleep), 1)} h" if sleep else "–", t("dash_sleep_sub"))
        logged = ctx.db.logged_meal_days((today - timedelta(days=6)).isoformat())
        self.tile_food.set(f"{ctx.n(len(logged))}/7", t("dash_nutrition_sub"))

        # ---- ring
        frac = (len(done_planned) / len(planned)) if planned else 0.0
        self.ring.set_value(frac, ctx.n(int(round(frac * 100))) + "%", "")
        self.ring_note.setText(t("dash_ring_note", done=ctx.n(len(done_planned)), total=ctx.n(len(planned))))

        # ---- today card
        clear_layout(self.today_card.lay)
        c = self.today_card
        c.add(label(t("wk_today"), "h2"))
        kind, session = ctx.session_for(today)
        if kind != "workout":
            c.add(label(t("wk_rest_day"), "muted", wrap=True))
            b = button(t("nav_recovery"), icon=icon("moon"))
            b.clicked.connect(lambda: ctx.navigate("recovery"))
            c.add(b)
        else:
            mins = workout.estimate_minutes(session)
            focus = ctx.schedule()[today.weekday()][1] or "full_body"
            c.add(label(f"{t('focus_' + focus)}  ·  ~{ctx.n(mins)} {t('unit_min')}", "muted"))
            for s in session[:7]:
                e = BY_ID[s["ex"]]
                c.add(label(f"•  {ctx.name(e)}   —   {ctx.n(s['sets'])} × {ctx.n(s['amount'])} "
                            f"{t('unit_sec') if s['kind'] == 'secs' else t('unit_reps')}", wrap=True))
            r = QHBoxLayout()
            b = button(t("wk_start"), "primary", icon("play", "#FFFFFF"))
            b.clicked.connect(lambda: ctx.navigate("workout"))
            b2 = button(t("nav_3d"), icon=icon("cube"))
            b2.clicked.connect(lambda: ctx.navigate("simulator", ex_id=session[0]["ex"]))
            r.addWidget(b)
            r.addWidget(b2)
            r.addStretch(1)
            c.add_layout(r)

        # ---- weekly bars (last 8 weeks)
        data = []
        for i in range(7, -1, -1):
            s = ws - timedelta(weeks=i)
            n = len(ctx.workouts_between(s, s + timedelta(days=6)))
            data.append((ctx.i18n.fmt_date(s)[5:] if ctx.i18n.lang == "en" else ctx.i18n.fmt_date(s)[5:], n))
        self.bars.num = lambda v: ctx.n(v)
        self.bars.set_data(data, ymax=7)

        # ---- tip
        clear_layout(self.tip_card.lay)
        self.tip_card.add(label(t("dash_tip"), "h2"))
        rec = ctx.db.recovery_between((today - timedelta(days=6)).isoformat(), today.isoformat())
        tips = recovery.suggestions(ctx.profile().get("age"), sleep, rec, len(ctx.workouts_between(today - timedelta(days=6), today)))
        self.tip_card.add(label(t(tips[0]), wrap=True))
        if len(tips) > 1:
            self.tip_card.add(label(t(tips[1]), "muted", wrap=True))
        b = button(t("nav_recovery"), "ghost")
        b.clicked.connect(lambda: ctx.navigate("recovery"))
        self.tip_card.add(b)
