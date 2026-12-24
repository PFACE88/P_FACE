"""Nutrition engine: energy estimate, meal plan generation, totals and substitutions.

Design rules (from the product brief):
  * never a calorie deficit - targets are at or above the estimated maintenance level;
  * support growth and muscle development with adequate protein and carbohydrate;
  * only foods the user accepts are planned; the user can exclude more or add their own foods.
These are general estimates, not medical or dietetic advice.
"""
import json
import random
from collections import Counter

from data.foods import FOODS, BY_ID as BASE_FOODS, SLOTS, SLOT_SHARE, TEMPLATES, WEEKLY_CAP

NUTRIENTS = ["kcal", "protein", "carbs", "fat", "fiber", "calcium", "iron"]
ACTIVITY = {"light": 1.45, "moderate": 1.6, "active": 1.75}


def estimate_targets(weight_kg, height_cm, age, sex="male", activity="moderate"):
    """Rough daily targets. Uses Mifflin-St Jeor x activity, then a small +8% for growth/muscle gain.

    The result is never below the maintenance estimate, so there is no automatic deficit.
    """
    weight_kg = float(weight_kg or 60)
    height_cm = float(height_cm or 165)
    age = int(age or 16)
    bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)
    maintenance = bmr * ACTIVITY.get(activity, 1.6)
    kcal = round(maintenance * 1.08 / 50) * 50
    protein = round(weight_kg * 1.6)                           # g, within common 1.2-2.0 g/kg range for active teens
    fat = round(kcal * 0.28 / 9)
    carbs = round((kcal - protein * 4 - fat * 9) / 4)
    fiber = max(20, round(kcal / 1000 * 14))
    return dict(kcal=int(kcal), protein=int(protein), carbs=int(carbs), fat=int(fat), fiber=int(fiber),
                maintenance=int(round(maintenance)))


class FoodBook:
    """Accepted foods + user's custom foods, minus anything the user excluded."""

    def __init__(self, db):
        self.db = db
        self.reload()

    def reload(self):
        self.foods = {f["id"]: dict(f) for f in FOODS}
        for c in self.db.custom_foods():
            self.foods[c["id"]] = dict(id=c["id"], name_en=c["name_en"] or c["id"], name_fa=c["name_fa"] or c["name_en"],
                                       kcal=c["kcal"], protein=c["protein"], carbs=c["carbs"], fat=c["fat"],
                                       fiber=c["fiber"], calcium=0.0, iron=0.0, group="custom", portion=100, custom=True)
        try:
            self.excluded = set(json.loads(self.db.get_setting("excluded_foods", "[]")))
        except ValueError:
            self.excluded = set()

    def set_excluded(self, food_id, excluded):
        if excluded:
            self.excluded.add(food_id)
        else:
            self.excluded.discard(food_id)
        self.db.set_setting("excluded_foods", json.dumps(sorted(self.excluded)))

    def available(self):
        return [f for f in self.foods.values() if f["id"] not in self.excluded]

    def get(self, food_id):
        return self.foods.get(food_id)

    def substitutes(self, food_id):
        """Same-group foods first (closest in energy density), then others - never excluded foods."""
        base = self.foods[food_id]
        cands = [f for f in self.available() if f["id"] != food_id]
        same = sorted([f for f in cands if f["group"] == base["group"]], key=lambda f: abs(f["kcal"] - base["kcal"]))
        other = [f for f in cands if f["group"] != base["group"] and f["group"] != "sweet"]
        return same + other

    def grams_for_same_energy(self, from_id, grams, to_id):
        a, b = self.foods[from_id], self.foods[to_id]
        return round(grams * a["kcal"] / max(b["kcal"], 1e-6) / 5) * 5

    def totals(self, items):
        """items: iterable of (food_id, grams) -> dict of nutrient totals."""
        t = {k: 0.0 for k in NUTRIENTS}
        for fid, g in items:
            f = self.foods.get(fid)
            if not f:
                continue
            for k in NUTRIENTS:
                t[k] += f.get(k, 0.0) * g / 100.0
        return t


def _scale_template(items, factor):
    return [(fid, max(5, round(g * factor / 5) * 5)) for fid, g in items]


def generate_week(book: FoodBook, target_kcal, seed=None):
    """Return {day_index: {slot: [(food_id, grams)]}} using only available foods.

    Variety rules: weekly limits per food (WEEKLY_CAP), no repeated lunch or dinner, and as little
    repetition as possible within a day or between neighbouring days. A new seed gives a new week.
    """
    rng = random.Random(seed)
    avail = {f["id"] for f in book.available()}
    used_food, used_meal = Counter(), Counter()
    plan, yesterday = {}, set()
    for d in range(7):
        day, today = {}, set()
        for slot in SLOTS:
            options = [(i, m) for i, m in enumerate(TEMPLATES[slot]) if all(fid in avail for fid, _ in m)]

            def score(option):
                i, meal = option
                ids = [fid for fid, _ in meal]
                over = sum(max(0, used_food[f] + 1 - WEEKLY_CAP.get(f, 4)) for f in ids)
                repeat = used_meal[slot, i]
                near = sum((f in today) * 3 + (f in yesterday) for f in ids)
                return over * 100 + repeat * 50 + near + rng.random() * 4

            if options:
                i, chosen = min(options, key=score)
                used_meal[slot, i] += 1
            else:                                               # everything excluded: build from what is left
                chosen = _fallback(slot, book)
            used_food.update(fid for fid, _ in chosen)
            today.update(fid for fid, _ in chosen)
            day[slot] = list(chosen)
        raw = sum(book.totals(day[s])["kcal"] for s in SLOTS)
        factor = target_kcal / raw if raw else 1.0
        factor = min(max(factor, 0.6), 1.8)
        plan[d] = {s: _scale_template(day[s], factor) for s in SLOTS}
        yesterday = today
    return plan


def _fallback(slot, book):
    avail = book.available()
    if not avail:
        return []
    want = {"breakfast": ["egg", "dairy", "carb"], "lunch": ["meat", "carb", "legume"],
            "dinner": ["meat", "carb", "legume", "egg"]}.get(slot, ["dairy", "nut", "fruit"])
    out = []
    for g in want:
        for f in avail:
            if f["group"] == g:
                out.append((f["id"], f["portion"]))
                break
    return out or [(avail[0]["id"], avail[0]["portion"])]


def save_plan(db, plan):
    db.clear_meal_plan()
    for d, slots in plan.items():
        for slot, items in slots.items():
            for fid, g in items:
                db.set_meal_plan_item(d, slot, fid, g)


def load_plan(db):
    plan = {d: {s: [] for s in SLOTS} for d in range(7)}
    for r in db.meal_plan():
        plan[r["day_index"]][r["slot"]].append((r["food_id"], r["grams"]))
    return plan


def day_totals(book, plan, day_index):
    items = [it for s in SLOTS for it in plan[day_index][s]]
    return book.totals(items)


def adherence(logged_days, total_days):
    return 0.0 if not total_days else min(1.0, len(logged_days) / total_days)
