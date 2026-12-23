"""Educational recovery guidance based on the user's own logs. This is NOT medical advice or a diagnosis."""
from statistics import mean


def sleep_target(age):
    """General guideline ranges (hours) used for suggestions only."""
    age = int(age or 16)
    if age < 14:
        return (9, 11)
    if age < 18:
        return (8, 10)
    return (7, 9)


def suggestions(age, sleep_rows, recovery_rows, workouts_last7):
    """Return a list of tip keys (localized in the UI) from the last week's records."""
    tips = []
    lo, hi = sleep_target(age)
    if sleep_rows:
        avg = mean(r["hours"] for r in sleep_rows)
        if avg < lo - 0.5:
            tips.append("tip_sleep_low")
        elif avg > hi + 1.5:
            tips.append("tip_sleep_high")
        else:
            tips.append("tip_sleep_ok")
        quality = mean(r.get("quality", 3) for r in sleep_rows)
        if quality < 2.5:
            tips.append("tip_sleep_quality")
    else:
        tips.append("tip_log_sleep")
    if recovery_rows:
        sore = mean(r["soreness"] for r in recovery_rows)
        energy = mean(r["energy"] for r in recovery_rows)
        if sore >= 4:
            tips.append("tip_sore_high")
        if energy <= 2:
            tips.append("tip_energy_low")
        if any(r["fatigue_note"] for r in recovery_rows[-3:]) and (sore >= 3 or energy <= 2):
            tips.append("tip_persistent_fatigue")
    if workouts_last7 >= 6:
        tips.append("tip_more_rest")
    tips += ["tip_hydrate", "tip_protein_carbs", "tip_stretch", "tip_pain"]
    return tips
