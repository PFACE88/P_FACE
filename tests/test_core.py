import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["MUSCLEFORGE_HOME"] = tempfile.mkdtemp(prefix="mf_test_")

from core.db import Database                       # noqa: E402
from data.exercises import EXERCISES, LEVELS, BY_ID  # noqa: E402
from data.foods import FOODS, SLOTS, AVOID          # noqa: E402
from data.gym import GYM_EXERCISES, substitutes, TEMPLATES as GYM_TEMPLATES, GYM_BY_ID  # noqa: E402
from engines import workout, nutrition, recovery    # noqa: E402
from engines.animations import ANIMS                # noqa: E402
from engines.rig import solve, bones, L             # noqa: E402


def fresh_db():
    return Database(Path(tempfile.mkdtemp(prefix="mf_db_")) / "t.db")


class TestDatabase(unittest.TestCase):
    def test_persistence_and_crud(self):
        d = fresh_db()
        path = d.path
        d.save_profile(name="Ali", level="beginner")
        rid = d.log_workout("squat", 3, reps=12)
        d.update_workout_log(rid, reps=15)
        d.close()
        d2 = Database(path)                                   # reopen = data survives
        self.assertEqual(d2.get_profile()["name"], "Ali")
        self.assertEqual(d2.query("SELECT reps FROM workout_log")[0]["reps"], 15)
        d2.delete("workout_log", rid)
        self.assertEqual(d2.query("SELECT * FROM workout_log"), [])

    def test_delete_whitelist(self):
        d = fresh_db()
        with self.assertRaises(ValueError):
            d.delete("profile; DROP TABLE settings", 1)

    def test_backup_restore(self):
        d = fresh_db()
        d.save_profile(name="Before")
        b = d.backup(Path(tempfile.mkdtemp()) / "b.db")
        d.save_profile(name="After")
        d.restore(b)
        self.assertEqual(d.get_profile()["name"], "Before")
        bad = Path(tempfile.mkdtemp()) / "bad.db"
        bad.write_bytes(b"not a database")
        with self.assertRaises(Exception):
            d.restore(bad)
        self.assertEqual(d.get_profile()["name"], "Before")

    def test_personal_records_and_series(self):
        d = fresh_db()
        d.log_gym_set("bench_press", 1, 8, 40, day="2026-01-01")
        d.log_gym_set("bench_press", 2, 6, 45, day="2026-01-08")
        d.log_gym_set("bench_press", 1, 8, 42.5, day="2026-01-08")
        pr = {r["exercise_id"]: r for r in d.personal_records()}["bench_press"]
        self.assertEqual(pr["weight_kg"], 45)
        self.assertEqual(pr["reps"], 6)
        self.assertEqual([r["weight_kg"] for r in d.strength_series("bench_press")], [40, 45])

    def test_sleep_validation_and_upsert(self):
        d = fresh_db()
        with self.assertRaises(ValueError):
            d.save_sleep("2026-01-01", 0)
        d.save_sleep("2026-01-01", 8)
        d.save_sleep("2026-01-01", 9)
        self.assertEqual(d.sleep_between("2026-01-01", "2026-01-01")[0]["hours"], 9)


class TestWorkoutEngine(unittest.TestCase):
    def test_every_exercise_has_animation_and_full_content(self):
        for e in EXERCISES:
            self.assertIn(e["id"], ANIMS, e["id"])
            for k in ("name_en", "name_fa", "steps_en", "steps_fa", "mistakes_en", "mistakes_fa",
                      "easier_en", "easier_fa", "harder_en", "harder_fa"):
                self.assertTrue(e[k], f"{e['id']}.{k}")
            self.assertEqual(len(e["steps_en"]), len(e["steps_fa"]))
            self.assertEqual(len(e["mistakes_en"]), len(e["mistakes_fa"]))
            self.assertTrue(e["muscles"])

    def test_beginners_never_get_advanced_exercises(self):
        for lv_i, lv in enumerate(LEVELS):
            for goals in (["general_fitness"], ["muscle"], ["core"], ["upper"], ["lower"], ["full_body"], ["flexibility"]):
                for focus in ("full_body", "upper", "lower", "core", "flexibility"):
                    for week in range(0, 9):
                        sess = workout.build_session(lv, goals, focus, week, rotation=week)
                        self.assertTrue(sess, (lv, goals, focus))
                        for s in sess:
                            self.assertLessEqual(BY_ID[s["ex"]]["min_level"], lv_i, (lv, s["ex"]))

    def test_prescription_progression_and_deload(self):
        p = [workout.prescription("squat", "beginner", w) for w in range(8)]
        self.assertGreater(p[2]["amount"], p[0]["amount"])
        self.assertTrue(p[3]["deload"])
        self.assertLess(p[3]["sets"], p[2]["sets"])
        self.assertGreater(p[4]["amount"], p[0]["amount"])        # next block starts higher
        with self.assertRaises(ValueError):
            workout.prescription("pike_pushup", "beginner")

    def test_schedule_has_rest_days_and_validation(self):
        for lv in range(4):
            sched = workout.default_schedule(LEVELS[lv])
            rest = [d for d, (k, _) in sched.items() if k == "rest"]
            self.assertGreaterEqual(len(rest), 2)
            self.assertEqual(workout.validate_schedule(sched), [])
        bad = {d: ("workout", "full_body") for d in range(7)}
        self.assertIn("warn_no_rest", workout.validate_schedule(bad))
        self.assertIn("warn_consecutive", workout.validate_schedule(bad))

    def test_goal_focus_respected(self):
        sess = workout.build_session("intermediate", ["core"], "core")
        mains = [BY_ID[s["ex"]] for s in sess if s["section"] == "main"]
        self.assertTrue(all("core" in m["tags"] for m in mains))
        sess = workout.build_session("beginner", ["flexibility"], "flexibility")
        self.assertTrue(all("flex" in BY_ID[s["ex"]]["tags"] for s in sess))


class TestNutrition(unittest.TestCase):
    def test_targets_never_below_maintenance(self):
        for w, h, a in ((45, 155, 14), (60, 170, 16), (80, 185, 17)):
            t = nutrition.estimate_targets(w, h, a)
            self.assertGreaterEqual(t["kcal"], t["maintenance"])
            self.assertGreater(t["protein"], 0)

    def test_plan_uses_only_accepted_foods_and_hits_energy(self):
        d = fresh_db()
        book = nutrition.FoodBook(d)
        target = 2600
        plan = nutrition.generate_week(book, target)
        accepted = {f["id"] for f in FOODS}
        self.assertEqual(sorted(plan), list(range(7)))
        for day in range(7):
            self.assertEqual(set(plan[day]), set(SLOTS))
            for slot in SLOTS:
                for fid, g in plan[day][slot]:
                    self.assertIn(fid, accepted)
                    self.assertGreater(g, 0)
            kcal = nutrition.day_totals(book, plan, day)["kcal"]
            self.assertAlmostEqual(kcal / target, 1.0, delta=0.08, msg=f"day {day}: {kcal}")
        names = " ".join(f["name_en"].lower() for f in FOODS)
        for banned in ("fish", "tuna", "eggplant", "green pea", "corn", "boiled egg", "scrambled", "soup", "dates", "raisin"):
            self.assertNotIn(banned, names)

    def test_week_is_varied_and_avoids_disliked_foods(self):
        from collections import Counter
        from data.foods import FOODS, TEMPLATES, WEEKLY_CAP, BY_ID
        for meals in TEMPLATES.values():
            for meal in meals:
                for fid, _ in meal:
                    self.assertIn(fid, BY_ID)
        for f in FOODS:
            for bad in ("fish", "tuna", "eggplant", "green pea", "corn", "boiled egg", "scrambled", "soup", "date",
                        "raisin"):
                self.assertNotIn(bad, f["name_en"].lower().replace("potato (boiled)", ""))
        d = Database(os.path.join(__import__("tempfile").mkdtemp(), "v.db"))
        book = nutrition.FoodBook(d)
        for seed in range(30):
            plan = nutrition.generate_week(book, 2600, seed=seed)
            count = Counter(f for day in plan.values() for meal in day.values() for f, _ in meal)
            for food, n in count.items():
                self.assertLessEqual(n, WEEKLY_CAP.get(food, 4), (seed, food))
            for slot in ("lunch", "dinner"):
                self.assertEqual(len({tuple(f for f, _ in plan[i][slot]) for i in range(7)}), 7, (seed, slot))
        self.assertNotEqual(nutrition.generate_week(book, 2600, seed=1), nutrition.generate_week(book, 2600, seed=2))
        d.close()

    def test_exclusion_and_substitutes(self):
        d = fresh_db()
        book = nutrition.FoodBook(d)
        book.set_excluded("milk", True)
        self.assertNotIn("milk", {f["id"] for f in book.available()})
        plan = nutrition.generate_week(book, 2400)
        used = {fid for day in plan.values() for items in day.values() for fid, _ in items}
        self.assertNotIn("milk", used)
        self.assertNotIn("milk", [f["id"] for f in book.substitutes("yogurt")])
        self.assertEqual(nutrition.FoodBook(d).excluded, {"milk"})          # persisted
        subs = book.substitutes("chicken")
        self.assertEqual(book.get(subs[0]["id"])["group"], "meat")

    def test_custom_food_roundtrip_and_save_load_plan(self):
        d = fresh_db()
        d.add_custom_food("my_bar", "My bar", "بار من", 400, 20, 40, 15, 5)
        book = nutrition.FoodBook(d)
        self.assertIn("my_bar", book.foods)
        plan = nutrition.generate_week(book, 2400)
        nutrition.save_plan(d, plan)
        loaded = nutrition.load_plan(d)
        self.assertEqual({k: sorted(v) for k, v in loaded[0].items()}, {k: sorted(v) for k, v in plan[0].items()})


class TestRecovery(unittest.TestCase):
    def test_tips(self):
        tips = recovery.suggestions(15, [dict(hours=5.5, quality=2)] * 3, [dict(soreness=5, energy=1, fatigue_note="x")], 6)
        for k in ("tip_sleep_low", "tip_sleep_quality", "tip_sore_high", "tip_energy_low", "tip_more_rest", "tip_pain"):
            self.assertIn(k, tips)
        self.assertIn("tip_log_sleep", recovery.suggestions(15, [], [], 0))


class TestGym(unittest.TestCase):
    def test_templates_reference_real_exercises_and_substitutes(self):
        for plan in GYM_TEMPLATES.values():
            for items in plan.values():
                for ex, sets, reps in items:
                    self.assertIn(ex, GYM_BY_ID)
        for e in GYM_EXERCISES:
            self.assertTrue(substitutes(e["id"]), e["id"])
            self.assertNotIn(e["id"], substitutes(e["id"]))


class TestAnimations(unittest.TestCase):
    def test_realistic_figure_renders_for_every_exercise(self):
        import numpy as np
        from engines.rig import solve
        from viewer3d import human
        from viewer3d.scene import build_scene, default_camera
        for sex in ("male", "female"):
            fig = human.body(sex)
            for k, a in ANIMS.items():
                pose = a.fn(0.3)
                self.assertTrue(np.isfinite(fig.pose(solve(pose), pose)).all(), (sex, k))
        for k in ANIMS:
            prims = build_scene(k, 0.3, default_camera(k), 200, 150)[0]
            layer = [q for q in prims if q["t"] == "image"][0]["rgba"]
            self.assertGreater(int((layer[..., 3] > 0).sum()), 150, k)

    def test_every_gym_exercise_has_a_demo_with_equipment(self):
        from data.gym import GYM_EXERCISES
        from engines.rig import solve
        for e in GYM_EXERCISES:
            self.assertIn(e["id"], ANIMS, e["id"])
            a = ANIMS[e["id"]]
            self.assertTrue(a.equip or a.props or e["id"] == "bench_dip", e["id"])

    def test_all_poses_finite_and_above_floor_and_limbs_rigid(self):
        import numpy as np
        for k, a in ANIMS.items():
            for i in range(48):
                J = solve(a.fn(i / 48))
                for v in J.values():
                    self.assertTrue(np.all(np.isfinite(v)), k)
                low = min(J[j][1] - r for _, ja, jb, r in bones() for j in (ja, jb))
                self.assertGreater(low, -0.07, f"{k} frame {i} sinks {low:.3f}")
                for ja, jb, length in (("hipL", "kneeL", L["thigh"]), ("kneeL", "ankleL", L["shank"]),
                                       ("shoulderL", "elbowL", L["upper_arm"]), ("elbowL", "wristL", L["forearm"])):
                    self.assertAlmostEqual(float(np.linalg.norm(J[ja] - J[jb])), length, places=6)

    def test_animations_actually_move(self):
        import numpy as np
        for k, a in ANIMS.items():
            pts = [np.concatenate([solve(a.fn(i / 12))[j] for j in ("wristL", "wristR", "ankleL", "ankleR", "head", "kneeL")]) for i in range(12)]
            spread = float(np.max(np.ptp(np.array(pts), axis=0)))
            if a.hold:                      # static holds only breathe; they must still change a little
                self.assertGreater(spread, 0.003, f"{k} has no motion at all")
            else:
                self.assertGreater(spread, 0.02, f"{k} does not move")

    def test_loops_are_seamless(self):
        import numpy as np
        for k, a in ANIMS.items():
            J0, J1 = solve(a.fn(0.0)), solve(a.fn(0.999))
            for j in ("head", "kneeL", "wristL"):
                self.assertLess(float(np.linalg.norm(J0[j] - J1[j])), 0.12, f"{k}.{j}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
