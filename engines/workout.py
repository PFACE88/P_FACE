"""Home-workout engine: level-safe prescriptions, weekly schedule and session building."""
from data.exercises import (EXERCISES, BY_ID, LEVELS, SETS_BY_LEVEL, REST_BY_LEVEL, level_index)

# Default training weekdays by level (0 = Monday). Everything else is a rest day.
DEFAULT_DAYS = {0: [0, 2, 5], 1: [0, 2, 4, 6][:3], 2: [0, 1, 3, 4], 3: [0, 1, 3, 4, 5]}
# Rotating session focus (full-body for lower levels; a split for higher levels)
FOCUS_CYCLE = {
    0: ["full_body", "full_body", "full_body"],
    1: ["full_body", "full_body", "full_body"],
    2: ["upper", "lower", "core", "full_body"],
    3: ["upper", "lower", "core", "upper", "full_body"],
}
GOAL_TO_TAG = {"general_fitness": "full", "muscle": "muscle", "core": "core", "upper": "upper", "lower": "lower",
               "full_body": "full", "flexibility": "flex"}


def allowed_exercises(level):
    """Only exercises whose minimum level is at or below the user's level."""
    lv = level_index(level)
    return [e for e in EXERCISES if e["min_level"] <= lv]


def prescription(ex_id, level, week=0):
    """Return dict(sets, amount, kind, rest, per_side, deload). `week` counts from the plan start (0-based)."""
    ex = BY_ID[ex_id]
    lv = level_index(level)
    if ex["min_level"] > lv:
        raise ValueError(f"{ex_id} is not suitable for level {level}")
    unit = 2 if ex["kind"] == "secs" else 1
    amount = ex["base"] + (lv - ex["min_level"]) * ex["step"]
    stretch = ex["role"] == "cooldown"
    if ex["role"] in ("warmup", "cooldown") and ex["step"] == 0:
        sets, rest = (1, 10) if ex["role"] == "cooldown" else (1, 15)
    else:
        sets, rest = SETS_BY_LEVEL[lv], REST_BY_LEVEL[lv]
    cycle_week = week % 4
    deload = cycle_week == 3 and ex["step"] != 0
    block = week // 4
    if ex["step"] != 0:
        amount += unit * ([0, 1, 2, 0][cycle_week] + min(block, 4))
        if deload:
            amount = max(unit, amount - unit * 3)
            sets = max(1, sets - 1)
    return dict(sets=sets, amount=amount, kind=ex["kind"], rest=rest, per_side=ex["per_side"],
                deload=deload, stretch=stretch)


def default_schedule(level):
    """{weekday: ('workout'|'rest', focus)} for the user's level."""
    lv = level_index(level)
    days = DEFAULT_DAYS[lv]
    cycle = FOCUS_CYCLE[lv]
    sched = {d: ("rest", "") for d in range(7)}
    for i, d in enumerate(days):
        sched[d] = ("workout", cycle[i % len(cycle)])
    return sched


def validate_schedule(schedule):
    """Return a list of warning keys for a user-edited schedule (never blocks the user)."""
    warns = []
    kinds = [schedule.get(d, ("rest", ""))[0] for d in range(7)]
    workouts = sum(k == "workout" for k in kinds)
    if workouts == 0:
        warns.append("warn_no_workouts")
    if workouts > 5:
        warns.append("warn_too_many_days")
    run = best = 0
    for k in kinds + kinds:                     # wrap around the week
        run = run + 1 if k != "rest" else 0
        best = max(best, run)
    if best > 3:
        warns.append("warn_consecutive")
    if kinds and not any(k == "rest" for k in kinds):
        warns.append("warn_no_rest")
    return warns


def _pick(pool, n, rotation, used):
    out = []
    if not pool:
        return out
    start = rotation % len(pool)
    for i in range(len(pool)):
        ex = pool[(start + i) % len(pool)]
        if ex["id"] not in used:
            out.append(ex)
            used.add(ex["id"])
        if len(out) == n:
            break
    return out


def build_session(level, goals, focus="full_body", week=0, rotation=0):
    """Return an ordered list of dicts: warmup + main + cooldown with prescriptions.

    goals: list of goal ids. focus: 'upper'|'lower'|'core'|'full_body'|'flexibility'.
    """
    allowed = allowed_exercises(level)
    lv = level_index(level)
    tags = {GOAL_TO_TAG[g] for g in goals if g in GOAL_TO_TAG} or {"full"}
    used = set()
    warm = [e for e in allowed if e["role"] == "warmup"]
    cool = [e for e in allowed if e["role"] == "cooldown"]
    mains = [e for e in allowed if e["role"] == "main"]

    if focus == "flexibility" or tags == {"flex"}:
        flex = [e for e in allowed if "flex" in e["tags"]]
        chosen = _pick(flex, min(6, len(flex)), rotation, used)
        return [dict(ex=e["id"], section="main", **prescription(e["id"], level, week)) for e in chosen]

    def fits(e):
        by_focus = {"upper": "upper", "lower": "lower", "core": "core", "full_body": None}[focus]
        if by_focus and by_focus not in e["tags"]:
            return False
        return True

    pool = [e for e in mains if fits(e)]
    # Prefer exercises matching the user's goals first, then the rest of the focus pool.
    goal_first = [e for e in pool if tags & set(e["tags"])]
    rest_pool = [e for e in pool if e not in goal_first]
    n_main = 5 if lv >= 1 else 4
    chosen = []
    if focus == "full_body":
        # one from each region for balance
        for region in ("upper", "lower", "core"):
            region_pool = [e for e in (goal_first + rest_pool) if region in e["tags"]]
            chosen += _pick(region_pool, 1, rotation, used)
        chosen += _pick(goal_first + rest_pool, n_main - len(chosen), rotation + 1, used)
    else:
        chosen += _pick(goal_first, n_main, rotation, used)
        chosen += _pick(rest_pool, n_main - len(chosen), rotation, used)

    session = []
    for e in _pick(warm, 2 if lv >= 1 else 1, rotation, used):
        session.append(dict(ex=e["id"], section="warmup", **prescription(e["id"], level, week)))
    for e in chosen:
        session.append(dict(ex=e["id"], section="main", **prescription(e["id"], level, week)))
    for e in _pick(cool, 2, rotation, used):
        session.append(dict(ex=e["id"], section="cooldown", **prescription(e["id"], level, week)))
    return session


def estimate_minutes(session):
    total = 0.0
    for s in session:
        work = s["amount"] * (1 if s["kind"] == "secs" else 3.5)
        if s["per_side"]:
            work *= 2
        total += s["sets"] * (work + s["rest"])
    return int(round(total / 60.0))


def easier_options(ex_id, level):
    """Lower-level exercises that train similar muscles (for 'make it easier')."""
    ex = BY_ID[ex_id]
    return [e["id"] for e in allowed_exercises(level)
            if e["id"] != ex_id and e["min_level"] < ex["min_level"] and set(e["muscles"]) & set(ex["muscles"][:2])]
