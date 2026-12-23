"""UI smoke test: builds every page in English and Persian, refreshes it with seeded data, drives key handlers,
renders every 3D animation through the Qt drawing code and checks that every translation key exists.

Uses real PySide6 (offscreen) when installed, otherwise the permissive stub in tests/qt_stub.py.
"""
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MUSCLEFORGE_HOME"] = tempfile.mkdtemp(prefix="mf_ui_")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    import PySide6.QtWidgets  # noqa: F401
    REAL_QT = True
except ImportError:
    from tests import qt_stub
    qt_stub.install()
    REAL_QT = False

from core.db import Database                          # noqa: E402
from core import i18n as i18n_mod                      # noqa: E402
from data.strings import STRINGS                       # noqa: E402
from data.exercises import EXERCISES, LEVELS, GOALS    # noqa: E402
from data.gym import GYM_EXERCISES, MUSCLE_GROUPS, TEMPLATES as GYM_TEMPLATES  # noqa: E402
from engines.animations import ANIMS                   # noqa: E402

MISSING = set()
_orig_t = i18n_mod.I18n.t


def _tracking_t(self, key, **kw):
    if key not in STRINGS.get(self.lang, {}):
        MISSING.add((self.lang, key))
    return _orig_t(self, key, **kw)


i18n_mod.I18n.t = _tracking_t

if REAL_QT:
    from PySide6.QtWidgets import QApplication
    APP = QApplication.instance() or QApplication([])
    from ui import theme
    theme.load_fonts()

from ui.context import AppContext                      # noqa: E402
from ui import kit                                     # noqa: E402
from ui.pages.dashboard import DashboardPage           # noqa: E402
from ui.pages.workout import WorkoutPage, WorkoutPlayer  # noqa: E402
from ui.pages.simulator import SimulatorPage           # noqa: E402
from ui.pages.gym import GymPage                       # noqa: E402
from ui.pages.nutrition import NutritionPage           # noqa: E402
from ui.pages.progress import ProgressPage             # noqa: E402
from ui.pages.recovery import RecoveryPage             # noqa: E402
from ui.pages.settings import SettingsPage             # noqa: E402
import ui.pages.workout as m_workout, ui.pages.gym as m_gym, ui.pages.nutrition as m_nut  # noqa: E402
import ui.pages.recovery as m_rec, ui.pages.settings as m_set  # noqa: E402

for mod in (kit, m_workout, m_gym, m_nut, m_rec, m_set):
    mod.confirm = lambda *a, **k: True                 # auto-accept confirmation dialogs


def seeded_ctx(lang):
    db = Database(Path(tempfile.mkdtemp(prefix="mf_ui_db_")) / "ui.db")
    db.save_profile(name="Sara", age=15, height_cm=165, weight_kg=55, level="beginner", goals="muscle,core")
    db.set_setting("lang", lang)
    db.set_setting("onboarded", "1")
    ctx = AppContext(db)
    ctx.i18n.set_lang(lang)
    ctx.ensure_meal_plan()
    today = date.today()
    for i in range(30):
        d = (today - timedelta(days=i)).isoformat()
        if i % 2 == 0:
            db.log_workout("squat", 3, reps=12, day=d)
            db.log_workout("plank", 3, seconds=30, day=d)
        db.save_sleep(d, 7 + (i % 3) * 0.5, 2 + i % 4)
        db.save_recovery(d, 1 + i % 5, 1 + (i + 2) % 5, "tired" if i % 6 == 0 else "", "football")
        db.log_gym_set("bench_press", 1, 8, 30 + i * 0.5, day=d)
        db.log_meal("lunch", "rice", 250, d)
        db.log_meal("lunch", "chicken", 150, d)
    for name, plan in GYM_TEMPLATES.items():
        for wd, items in plan.items():
            for ex, sets, reps in items:
                db.add_gym_plan_item(ctx.t(name), wd, ex, sets, reps)
    return ctx


class TestTranslations(unittest.TestCase):
    def test_both_languages_have_identical_keys(self):
        self.assertEqual(set(STRINGS["en"]), set(STRINGS["fa"]))
        for lang in STRINGS:
            for k, v in STRINGS[lang].items():
                self.assertTrue(v.strip(), (lang, k))
        # placeholders must match between languages
        import re
        for k in STRINGS["en"]:
            self.assertEqual(sorted(re.findall(r"\{(\w+)\}", STRINGS["en"][k])),
                             sorted(re.findall(r"\{(\w+)\}", STRINGS["fa"][k])), k)

    def test_dynamic_key_families_exist(self):
        need = []
        need += [f"lv_{i}" for i in range(4)] + [f"wk_level_note_{i}" for i in range(4)]
        need += [f"goal_{g}" for g in GOALS] + [f"mg_{g}" for g in MUSCLE_GROUPS]
        need += [f"eq_{e['equipment']}" for e in GYM_EXERCISES] + [f"m_{m}" for e in EXERCISES for m in e["muscles"]]
        need += [f"kind_{e['kind']}" for e in EXERCISES] + [f"wd{i}" for i in range(7)]
        need += [f"focus_{f}" for f in ("full_body", "upper", "lower", "core", "flexibility")]
        need += [f"sec_{s}" for s in ("warmup", "main", "cooldown")] + [f"plan_{n}" for n in ("full3", "upper_lower", "ppl")]
        need += [f"slot_{s}" for s in ("breakfast", "snack1", "lunch", "snack2", "dinner", "snack3")]
        need += [f"view_{v}" for v in ("side", "front", "back", "top", "angle")] + [f"act_{a}" for a in ("light", "moderate", "active")]
        need += [f"filter_{f}" for f in ("all", "upper", "lower", "core", "flex")] + [f"size_{s}" for s in ("small", "normal", "large")]
        for a in ANIMS.values():
            need += [k for _, k in a.phases] + [lbl for _, _, _, lbl in a.guides]
        for k in set(need):
            self.assertIn(k, STRINGS["en"], k)
        import engines.recovery as rec
        tips = rec.suggestions(15, [dict(hours=5, quality=1)], [dict(soreness=5, energy=1, fatigue_note="x")], 7) + rec.suggestions(15, [dict(hours=12, quality=3)], [], 0)
        for k in tips + ["warn_no_workouts", "warn_too_many_days", "warn_consecutive", "warn_no_rest"]:
            self.assertIn(k, STRINGS["en"], k)


class TestPages(unittest.TestCase):
    def _build_all(self, lang):
        ctx = seeded_ctx(lang)
        pages = {}
        for cls in (DashboardPage, WorkoutPage, SimulatorPage, GymPage, NutritionPage, ProgressPage, RecoveryPage, SettingsPage):
            p = cls(ctx)
            if not REAL_QT:                       # stubbed date widgets cannot supply dates
                iso = date.today().isoformat()
                for attr in ("_log_day", "_sday", "_rday"):
                    if hasattr(p, attr):
                        setattr(p, attr, lambda iso=iso: iso)
            p.refresh()
            pages[cls.__name__] = p
        return ctx, pages

    def test_pages_build_and_refresh_in_both_languages(self):
        for lang in ("en", "fa"):
            self._build_all(lang)
        self.assertEqual(sorted(k for k in MISSING), [], f"missing translation keys: {sorted(MISSING)}")

    def test_handlers(self):
        for lang in ("en", "fa"):
            ctx, pg = self._build_all(lang)
            today = date.today().isoformat()
            # workout page
            w = pg["WorkoutPage"]
            w._reset_schedule()
            w._level_changed(["intermediate"])
            w._goals_changed(["core", "upper"])
            w.refresh()
            session = ctx.session_for(date.today())[1] or ctx.session_for(date.today() + timedelta(days=1))[1]
            if session:
                w._log_one(session[0])
            # nutrition
            n = pg["NutritionPage"]
            n._log_day = lambda: today
            n._regenerate()
            n._log_plan_day()
            n._fill_log()
            n._toggle_food("milk", False)
            self.assertIn("milk", ctx.book.excluded)
            n.refresh()
            # recovery
            r = pg["RecoveryPage"]
            r._sday = r._rday = lambda: today
            r.s_hours.value = lambda: 8.0
            r.s_quality.value = lambda: 4
            r.s_note.text = lambda: "ok"
            r.r_sore.value = lambda: 2
            r.r_energy.value = lambda: 4
            r.r_fatigue.toPlainText = lambda: ""
            r.r_activity.text = lambda: "walk"
            r._save_sleep()
            r._save_recovery()
            r._toggle_rest(3, True)
            r.refresh()
            self.assertEqual(ctx.db.one("SELECT hours FROM sleep_log WHERE day=?", (today,))["hours"], 8.0)
            # gym
            g = pg["GymPage"]
            g.refresh()
            g._log_set("bench_press", 2, 40.0, 8)
            g._fill_history()
            # simulator: every exercise
            s = pg["SimulatorPage"]
            from data.gym import GYM_EXERCISES
            for g in GYM_EXERCISES:
                s.show_exercise(g["id"])
                self.assertEqual(s.current, g["id"])
            for e in EXERCISES:
                s.show_exercise(e["id"])
            # progress both periods
            p = pg["ProgressPage"]
            p._period(["month"])
            p._period(["week"])
        self.assertEqual(sorted(MISSING), [])

    def test_workout_player_logs_exercises(self):
        ctx = seeded_ctx("en")
        from engines.workout import build_session
        session = build_session("beginner", ["muscle"], "full_body", 0)
        dlg = WorkoutPlayer(ctx, session)
        before = ctx.db.one("SELECT COUNT(*) AS n FROM workout_log")["n"]
        guard = 0
        while dlg.idx < len(session) and guard < 400:
            dlg._set_done()
            if getattr(dlg, "_timed_started", False):       # timed hold: finish it instantly
                dlg.remaining = 1
                dlg._tick()
            if dlg.resting:
                dlg._set_done()                              # skip rest
            guard += 1
        dlg._finish()
        after = ctx.db.one("SELECT COUNT(*) AS n FROM workout_log")["n"]
        self.assertEqual(after - before, len(session))


class TestViewerDrawing(unittest.TestCase):
    def test_every_animation_draws_every_view(self):
        from ui.viewer_widget import ViewerWidget, VIEWS
        v = ViewerWidget()
        v.width, v.height = (lambda: 800), (lambda: 600)
        v.isVisible = lambda: True
        for anim in ANIMS:
            v.set_exercise(anim, {}, autoplay=False)
            for view in VIEWS:
                v.set_view(view)
                for ph in (0.0, 0.3, 0.77):
                    v.set_phase(ph)
                    v.paintEvent(None)
        v.set_playing(True)
        v._tick()


if __name__ == "__main__":
    unittest.main(verbosity=1)
