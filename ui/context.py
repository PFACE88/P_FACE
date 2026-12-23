"""Shared application state handed to every page (database, language, food book, helpers)."""
from datetime import date, timedelta

from core.db import Database
from core.i18n import I18n
from data.exercises import LEVELS, GOALS, BY_ID
from engines import workout, nutrition


class AppContext:
    def __init__(self, db: Database):
        self.db = db
        self.i18n = I18n(db.get_setting("lang", "en"))
        self.book = nutrition.FoodBook(db)
        self.navigate = lambda page, **kw: None       # set by MainWindow
        self.toast = lambda text: None                # set by MainWindow
        self.relanguage = lambda: None                # set by MainWindow

    # ---- text ----
    def t(self, key, **kw):
        return self.i18n.t(key, **kw)

    def n(self, value, decimals=0):
        return self.i18n.num(value, decimals)

    def name(self, d, field="name"):
        return self.i18n.pick(d, field)

    # ---- profile ----
    def profile(self):
        return self.db.get_profile() or {}

    def level(self):
        lv = self.profile().get("level") or "complete_beginner"
        return lv if lv in LEVELS else "complete_beginner"

    def goals(self):
        raw = self.profile().get("goals") or "general_fitness"
        g = [x for x in raw.split(",") if x in GOALS]
        return g or ["general_fitness"]

    def is_first_run(self):
        return self.db.get_setting("onboarded", "0") != "1"

    def sex(self):
        return self.db.get_setting("sex", "male")

    def activity(self):
        return self.db.get_setting("activity", "moderate")

    # ---- schedule ----
    def start_date(self):
        s = self.db.get_setting("start_date")
        if not s:
            s = date.today().isoformat()
            self.db.set_setting("start_date", s)
        return date.fromisoformat(s)

    def week_index(self, on=None):
        on = on or date.today()
        return max(0, (on - self.start_date()).days // 7)

    def schedule(self):
        """{weekday: (kind, focus)}; falls back to the level's default and stores it on first use."""
        stored = self.db.get_schedule()
        if len(stored) < 7:
            for d, (k, f) in workout.default_schedule(self.level()).items():
                if d not in stored:
                    self.db.set_schedule_day(d, k, f)
            stored = self.db.get_schedule()
        return {d: (r["kind"], r["focus"]) for d, r in stored.items()}

    def reset_schedule_to_default(self):
        for d, (k, f) in workout.default_schedule(self.level()).items():
            self.db.set_schedule_day(d, k, f)

    def session_for(self, day: date):
        kind, focus = self.schedule().get(day.weekday(), ("rest", ""))
        if kind != "workout":
            return kind, []
        wk = self.week_index(day)
        return kind, workout.build_session(self.level(), self.goals(), focus or "full_body", wk, rotation=day.toordinal() // 7 + day.weekday())

    # ---- nutrition ----
    def targets(self):
        p = self.profile()
        return nutrition.estimate_targets(p.get("weight_kg"), p.get("height_cm"), p.get("age"), self.sex(), self.activity())

    def ensure_meal_plan(self):
        if not self.db.meal_plan():
            nutrition.save_plan(self.db, nutrition.generate_week(self.book, self.targets()["kcal"]))

    # ---- stats ----
    def workouts_between(self, start: date, end: date):
        rows = self.db.query("SELECT DISTINCT day FROM workout_log WHERE day BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))
        return {r["day"] for r in rows}

    def streak(self):
        days = self.workouts_between(date.today() - timedelta(days=365), date.today())
        sched = self.schedule()
        d, n = date.today(), 0
        # count back over consecutive *scheduled* workout days that were completed; rest days do not break it
        if d.isoformat() not in days:
            d -= timedelta(days=1)
        for _ in range(366):
            kind = sched.get(d.weekday(), ("rest", ""))[0]
            if d.isoformat() in days:
                n += 1
            elif kind == "workout":
                break
            d -= timedelta(days=1)
        return n

    def planned_days_between(self, start: date, end: date):
        sched = self.schedule()
        out, d = [], start
        while d <= end:
            if sched.get(d.weekday(), ("rest", ""))[0] == "workout":
                out.append(d)
            d += timedelta(days=1)
        return out
