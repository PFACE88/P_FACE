"""SQLite storage layer. Every write commits immediately (automatic saving)."""
import shutil
import sqlite3
import threading
from datetime import datetime, date
from pathlib import Path

from .paths import db_path, backup_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS profile(
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT, age INTEGER, height_cm REAL, weight_kg REAL,
    level TEXT DEFAULT 'complete_beginner', goals TEXT DEFAULT 'general_fitness');
CREATE TABLE IF NOT EXISTS schedule(
    weekday INTEGER PRIMARY KEY,            -- 0=Monday .. 6=Sunday
    kind TEXT NOT NULL,                     -- 'workout' | 'rest' | 'gym'
    focus TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS workout_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL, exercise_id TEXT NOT NULL,
    sets INTEGER, reps INTEGER, seconds INTEGER, note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS gym_plan(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, weekday INTEGER, exercise_id TEXT NOT NULL,
    sets INTEGER DEFAULT 3, reps INTEGER DEFAULT 10, position INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS gym_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL, exercise_id TEXT NOT NULL,
    set_no INTEGER, reps INTEGER, weight_kg REAL, note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS meal_plan(
    day_index INTEGER NOT NULL, slot TEXT NOT NULL, food_id TEXT NOT NULL,
    grams REAL NOT NULL, PRIMARY KEY(day_index, slot, food_id));
CREATE TABLE IF NOT EXISTS meal_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL, slot TEXT NOT NULL, food_id TEXT NOT NULL, grams REAL NOT NULL);
CREATE TABLE IF NOT EXISTS custom_foods(
    id TEXT PRIMARY KEY, name_en TEXT, name_fa TEXT,
    kcal REAL, protein REAL, carbs REAL, fat REAL, fiber REAL);
CREATE TABLE IF NOT EXISTS sleep_log(
    day TEXT PRIMARY KEY, hours REAL NOT NULL, quality INTEGER DEFAULT 3, note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS recovery_log(
    day TEXT PRIMARY KEY, soreness INTEGER DEFAULT 1, energy INTEGER DEFAULT 3,
    fatigue_note TEXT DEFAULT '', activity TEXT DEFAULT '');
"""

TABLES_BY_NAME = {"workout_log", "gym_log", "gym_plan", "meal_log"}


class Database:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else db_path()
        self._lock = threading.RLock()
        self._open()

    def _open(self):
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        with self._lock:
            self.conn.executescript(SCHEMA)
            self.conn.execute("INSERT OR IGNORE INTO profile(id) VALUES (1)")
            self.conn.commit()

    # ---------- generic helpers ----------
    def execute(self, sql, params=()):
        with self._lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def query(self, sql, params=()):
        with self._lock:
            return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def one(self, sql, params=()):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def delete_gym_plan(self, name):
        self.execute("DELETE FROM gym_plan WHERE name=?", (name,))

    def gym_plans(self):
        return self.query("SELECT * FROM gym_plan ORDER BY name, weekday, position, id")

    def delete_custom_food(self, food_id):
        self.execute("DELETE FROM custom_foods WHERE id=?", (food_id,))

    def update_meal_log(self, row_id, grams):
        self.execute("UPDATE meal_log SET grams=? WHERE id=?", (grams, row_id))

    def update_gym_log(self, row_id, reps, weight_kg):
        self.execute("UPDATE gym_log SET reps=?, weight_kg=? WHERE id=?", (reps, weight_kg, row_id))

    def delete(self, table: str, row_id: int):
        if table not in TABLES_BY_NAME:
            raise ValueError(f"cannot delete from {table}")
        self.execute(f"DELETE FROM {table} WHERE id=?", (row_id,))

    # ---------- settings & profile ----------
    def get_setting(self, key, default=None):
        r = self.one("SELECT value FROM settings WHERE key=?", (key,))
        return r["value"] if r else default

    def set_setting(self, key, value):
        self.execute("INSERT INTO settings(key,value) VALUES(?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

    def get_profile(self):
        return self.one("SELECT * FROM profile WHERE id=1")

    def save_profile(self, **fields):
        allowed = {"name", "age", "height_cm", "weight_kg", "level", "goals"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        cols = ", ".join(f"{k}=?" for k in fields)
        self.execute(f"UPDATE profile SET {cols} WHERE id=1", tuple(fields.values()))

    # ---------- schedule ----------
    def get_schedule(self):
        return {r["weekday"]: r for r in self.query("SELECT * FROM schedule ORDER BY weekday")}

    def set_schedule_day(self, weekday: int, kind: str, focus: str = ""):
        self.execute("INSERT INTO schedule(weekday,kind,focus) VALUES(?,?,?) "
                     "ON CONFLICT(weekday) DO UPDATE SET kind=excluded.kind, focus=excluded.focus",
                     (weekday, kind, focus))

    # ---------- workout logging ----------
    def log_workout(self, exercise_id, sets, reps=0, seconds=0, note="", day=None):
        return self.execute(
            "INSERT INTO workout_log(day,exercise_id,sets,reps,seconds,note) VALUES(?,?,?,?,?,?)",
            (day or date.today().isoformat(), exercise_id, sets, reps, seconds, note)).lastrowid

    def update_workout_log(self, row_id, **f):
        allowed = {"sets", "reps", "seconds", "note", "day"}
        f = {k: v for k, v in f.items() if k in allowed}
        if f:
            self.execute(f"UPDATE workout_log SET {', '.join(k + '=?' for k in f)} WHERE id=?",
                         (*f.values(), row_id))

    def workout_days(self, since: str):
        return [r["day"] for r in self.query(
            "SELECT DISTINCT day FROM workout_log WHERE day>=? ORDER BY day", (since,))]

    # ---------- gym ----------
    def log_gym_set(self, exercise_id, set_no, reps, weight_kg, note="", day=None):
        return self.execute(
            "INSERT INTO gym_log(day,exercise_id,set_no,reps,weight_kg,note) VALUES(?,?,?,?,?,?)",
            (day or date.today().isoformat(), exercise_id, set_no, reps, weight_kg, note)).lastrowid

    def personal_records(self):
        """Best weight per exercise, with the reps it was lifted for."""
        return self.query(
            "SELECT exercise_id, MAX(weight_kg) AS weight_kg, "
            "(SELECT reps FROM gym_log g2 WHERE g2.exercise_id=g.exercise_id "
            " ORDER BY weight_kg DESC, reps DESC LIMIT 1) AS reps, "
            "(SELECT day FROM gym_log g3 WHERE g3.exercise_id=g.exercise_id "
            " ORDER BY weight_kg DESC, day ASC LIMIT 1) AS day "
            "FROM gym_log g GROUP BY exercise_id ORDER BY exercise_id")

    def strength_series(self, exercise_id):
        """Best set weight per day for one exercise (strength progression)."""
        return self.query(
            "SELECT day, MAX(weight_kg) AS weight_kg FROM gym_log "
            "WHERE exercise_id=? GROUP BY day ORDER BY day", (exercise_id,))

    def add_gym_plan_item(self, name, weekday, exercise_id, sets=3, reps=10):
        pos = self.one("SELECT COALESCE(MAX(position),-1)+1 AS p FROM gym_plan WHERE name=? AND weekday=?",
                       (name, weekday))["p"]
        return self.execute(
            "INSERT INTO gym_plan(name,weekday,exercise_id,sets,reps,position) VALUES(?,?,?,?,?,?)",
            (name, weekday, exercise_id, sets, reps, pos)).lastrowid

    def update_gym_plan_item(self, row_id, **f):
        allowed = {"exercise_id", "sets", "reps", "weekday", "position"}
        f = {k: v for k, v in f.items() if k in allowed}
        if f:
            self.execute(f"UPDATE gym_plan SET {', '.join(k + '=?' for k in f)} WHERE id=?",
                         (*f.values(), row_id))

    # ---------- nutrition ----------
    def set_meal_plan_item(self, day_index, slot, food_id, grams):
        self.execute("INSERT INTO meal_plan(day_index,slot,food_id,grams) VALUES(?,?,?,?) "
                     "ON CONFLICT(day_index,slot,food_id) DO UPDATE SET grams=excluded.grams",
                     (day_index, slot, food_id, grams))

    def remove_meal_plan_item(self, day_index, slot, food_id):
        self.execute("DELETE FROM meal_plan WHERE day_index=? AND slot=? AND food_id=?",
                     (day_index, slot, food_id))

    def clear_meal_plan(self):
        self.execute("DELETE FROM meal_plan")

    def meal_plan(self):
        return self.query("SELECT * FROM meal_plan ORDER BY day_index, slot")

    def log_meal(self, slot, food_id, grams, day=None):
        return self.execute("INSERT INTO meal_log(day,slot,food_id,grams) VALUES(?,?,?,?)",
                            (day or date.today().isoformat(), slot, food_id, grams)).lastrowid

    def meals_on(self, day):
        return self.query("SELECT * FROM meal_log WHERE day=? ORDER BY id", (day,))

    def logged_meal_days(self, since):
        return [r["day"] for r in self.query(
            "SELECT DISTINCT day FROM meal_log WHERE day>=?", (since,))]

    def add_custom_food(self, food_id, name_en, name_fa, kcal, protein, carbs, fat, fiber):
        self.execute("INSERT OR REPLACE INTO custom_foods VALUES(?,?,?,?,?,?,?,?)",
                     (food_id, name_en, name_fa, kcal, protein, carbs, fat, fiber))

    def custom_foods(self):
        return self.query("SELECT * FROM custom_foods")

    # ---------- sleep & recovery ----------
    def save_sleep(self, day, hours, quality=3, note=""):
        if not 0 < hours <= 24:
            raise ValueError("hours must be between 0 and 24")
        self.execute("INSERT INTO sleep_log(day,hours,quality,note) VALUES(?,?,?,?) "
                     "ON CONFLICT(day) DO UPDATE SET hours=excluded.hours, quality=excluded.quality, "
                     "note=excluded.note", (day, hours, quality, note))

    def delete_sleep(self, day):
        self.execute("DELETE FROM sleep_log WHERE day=?", (day,))

    def sleep_between(self, start, end):
        return self.query("SELECT * FROM sleep_log WHERE day BETWEEN ? AND ? ORDER BY day", (start, end))

    def save_recovery(self, day, soreness=1, energy=3, fatigue_note="", activity=""):
        self.execute("INSERT INTO recovery_log(day,soreness,energy,fatigue_note,activity) VALUES(?,?,?,?,?) "
                     "ON CONFLICT(day) DO UPDATE SET soreness=excluded.soreness, energy=excluded.energy, "
                     "fatigue_note=excluded.fatigue_note, activity=excluded.activity",
                     (day, soreness, energy, fatigue_note, activity))

    def delete_recovery(self, day):
        self.execute("DELETE FROM recovery_log WHERE day=?", (day,))

    def recovery_between(self, start, end):
        return self.query("SELECT * FROM recovery_log WHERE day BETWEEN ? AND ? ORDER BY day", (start, end))

    # ---------- backup / restore ----------
    def backup(self, dest: Path | str | None = None) -> Path:
        dest = Path(dest) if dest else backup_dir() / f"muscleforge_{datetime.now():%Y%m%d_%H%M%S}.db"
        with self._lock:
            out = sqlite3.connect(dest)
            try:
                self.conn.backup(out)       # consistent online copy
            finally:
                out.close()
        return dest

    def restore(self, src: Path | str):
        src = Path(src)
        probe = sqlite3.connect(src)
        try:
            ok = probe.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            names = {r[0] for r in probe.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            probe.close()
        if not ok or not {"profile", "settings"} <= names:
            raise ValueError("Not a valid MuscleForge backup")
        safety = self.backup(backup_dir() / f"before_restore_{datetime.now():%Y%m%d_%H%M%S}.db")
        with self._lock:
            self.conn.close()
            shutil.copyfile(src, self.path)
            self._open()
        return safety

    def close(self):
        with self._lock:
            self.conn.close()
