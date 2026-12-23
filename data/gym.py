"""Gym exercise database, muscle groups and starter plan templates.

`sub` groups exercises that train the same movement pattern and can replace each other.
Their 3D demonstrations live in engines/gym_animations.py, keyed by the same ids.
"""

MUSCLE_GROUPS = ["chest", "back", "shoulders", "biceps", "triceps", "quads", "hamstrings", "glutes", "calves", "core"]


def _g(id, group, en, fa, equip, sub, how_en, how_fa):
    return dict(id=id, group=group, name_en=en, name_fa=fa, equipment=equip, sub=sub, how_en=how_en, how_fa=how_fa)


GYM_EXERCISES = [
    _g("bench_press", "chest", "Barbell Bench Press", "پرس سینه با هالتر", "barbell", "h_press",
       "Lower the bar to mid-chest under control, press up. Use a spotter and start light.",
       "هالتر را کنترل‌شده تا وسط سینه پایین بیاورید و فشار دهید. با کمک‌یار و وزنه سبک شروع کنید."),
    _g("db_bench", "chest", "Dumbbell Bench Press", "پرس سینه با دمبل", "dumbbell", "h_press",
       "Press two dumbbells from chest level to straight arms, keeping wrists stacked over elbows.",
       "دو دمبل را از سطح سینه تا صاف شدن بازوها فشار دهید؛ مچ‌ها بالای آرنج باشند."),
    _g("machine_chest_press", "chest", "Machine Chest Press", "پرس سینه دستگاه", "machine", "h_press",
       "Adjust the seat so handles are at mid-chest; press forward without locking out hard.",
       "صندلی را تنظیم کنید تا دسته‌ها هم‌سطح وسط سینه باشند؛ بدون قفل شدید به جلو فشار دهید."),
    _g("incline_db_press", "chest", "Incline Dumbbell Press", "پرس بالا سینه دمبل", "dumbbell", "h_press",
       "Bench at 30°; press dumbbells up and slightly together.", "نیمکت ۳۰ درجه؛ دمبل‌ها را بالا و کمی به‌هم نزدیک فشار دهید."),
    _g("cable_fly", "chest", "Cable Fly", "قفسه سینه کابل", "cable", "fly",
       "With a slight elbow bend, bring handles together in an arc in front of the chest.",
       "با کمی خمیدگی آرنج، دسته‌ها را قوسی جلوی سینه به هم نزدیک کنید."),
    _g("lat_pulldown", "back", "Lat Pulldown", "زیربغل سیم‌کش", "cable", "v_pull",
       "Pull the bar to your upper chest, leading with the elbows; control the return.",
       "میله را به بالای سینه بکشید و با آرنج‌ها هدایت کنید؛ برگشت کنترل‌شده."),
    _g("assisted_pullup", "back", "Assisted Pull-up", "بارفیکس کمکی", "machine", "v_pull",
       "Use the assist weight so you can complete clean reps; pull chin over the bar.",
       "از وزنه کمکی استفاده کنید تا تکرارها تمیز باشد؛ چانه را بالای میله ببرید."),
    _g("seated_row", "back", "Seated Cable Row", "پارویی نشسته کابل", "cable", "h_pull",
       "Sit tall, pull the handle to your belly button, squeeze shoulder blades.",
       "صاف بنشینید، دسته را به ناف بکشید و کتف‌ها را به هم نزدیک کنید."),
    _g("db_row", "back", "One-arm Dumbbell Row", "پارویی تک‌دست دمبل", "dumbbell", "h_pull",
       "Hand and knee on a bench, flat back; pull the dumbbell to the hip.",
       "یک دست و زانو روی نیمکت، کمر صاف؛ دمبل را به سمت لگن بکشید."),
    _g("ohp", "shoulders", "Dumbbell Shoulder Press", "پرس شانه دمبل", "dumbbell", "v_press",
       "Press dumbbells overhead from shoulder height without arching the back.",
       "دمبل‌ها را از کنار شانه بالای سر فشار دهید و کمر را قوس ندهید."),
    _g("machine_shoulder_press", "shoulders", "Machine Shoulder Press", "پرس شانه دستگاه", "machine", "v_press",
       "Adjust the seat so handles start at ear height; press up smoothly.",
       "صندلی را تنظیم کنید تا دسته‌ها هم‌سطح گوش باشند؛ روان فشار دهید."),
    _g("lateral_raise", "shoulders", "Dumbbell Lateral Raise", "نشر از جانب", "dumbbell", "lat_raise",
       "Raise light dumbbells to shoulder height with soft elbows; lower slowly.",
       "دمبل‌های سبک را با آرنج نرم تا سطح شانه بالا ببرید؛ آهسته پایین بیاورید."),
    _g("face_pull", "shoulders", "Cable Face Pull", "فیس‌پول", "cable", "rear_delt",
       "Pull the rope to your face, elbows high, squeeze the rear shoulders.",
       "طناب را به صورت بکشید؛ آرنج‌ها بالا و عضلات پشت شانه منقبض."),
    _g("db_curl", "biceps", "Dumbbell Curl", "جلو بازو دمبل", "dumbbell", "curl",
       "Curl without swinging; keep elbows beside your ribs.", "بدون تاب دادن بالا بیاورید؛ آرنج‌ها کنار پهلو."),
    _g("barbell_curl", "biceps", "Barbell Curl", "جلو بازو هالتر", "barbell", "curl",
       "Keep the torso still and curl the bar to shoulder height.", "تنه ثابت و هالتر را تا سطح شانه بالا بیاورید."),
    _g("hammer_curl", "biceps", "Hammer Curl", "جلو بازو چکشی", "dumbbell", "curl",
       "Neutral grip, thumbs up; curl without rotating the wrists.", "گرفتن خنثی؛ بدون چرخش مچ بالا بیاورید."),
    _g("pushdown", "triceps", "Cable Triceps Pushdown", "پشت بازو سیم‌کش", "cable", "tri_ext",
       "Elbows pinned to the sides; press down until arms are straight.", "آرنج‌ها چسبیده به پهلو؛ تا صاف شدن بازو فشار دهید."),
    _g("overhead_ext", "triceps", "Overhead Dumbbell Extension", "پشت بازو بالای سر", "dumbbell", "tri_ext",
       "Hold one dumbbell overhead and lower it behind the head, elbows pointing up.", "یک دمبل بالای سر؛ پشت سر پایین ببرید و آرنج‌ها بالا باشند."),
    _g("bench_dip", "triceps", "Bench Dip", "دیپ نیمکت", "bench", "tri_ext",
       "Hands on a bench behind you; lower to 90° and press up.", "دست‌ها روی نیمکت پشت بدن؛ تا ۹۰ درجه پایین بروید و بالا بیایید."),
    _g("goblet_squat", "quads", "Goblet Squat", "اسکوات گابلت", "dumbbell", "squat",
       "Hold a dumbbell at the chest; sit between your hips with an upright torso.", "دمبل را جلوی سینه بگیرید؛ با تنه صاف پایین بنشینید."),
    _g("back_squat", "quads", "Barbell Back Squat", "اسکوات هالتر", "barbell", "squat",
       "Bar on upper back, brace, squat to comfortable depth. Learn technique with an empty bar first.", "هالتر روی بالای کمر؛ شکم را سفت کنید و تا عمق راحت پایین بروید. ابتدا با هالتر خالی تمرین کنید."),
    _g("leg_press", "quads", "Leg Press", "پرس پا", "machine", "squat",
       "Feet shoulder-width, lower until knees are about 90°, press without locking knees.", "پاها به اندازه عرض شانه؛ تا ۹۰ درجه زانو پایین بیایید و بدون قفل زانو فشار دهید."),
    _g("leg_extension", "quads", "Leg Extension", "جلو ران دستگاه", "machine", "knee_ext",
       "Extend the knees smoothly; pause briefly and lower slowly.", "زانوها را روان صاف کنید؛ کمی مکث و آهسته برگردید."),
    _g("rdl", "hamstrings", "Romanian Deadlift", "ددلیفت رومانیایی", "barbell", "hinge",
       "Hinge at the hips with a flat back, bar close to legs, feel the hamstrings stretch.", "از لگن خم شوید، کمر صاف و هالتر نزدیک پا؛ کشش پشت ران را حس کنید."),
    _g("db_rdl", "hamstrings", "Dumbbell Romanian Deadlift", "ددلیفت رومانیایی دمبل", "dumbbell", "hinge",
       "Same hinge pattern with dumbbells beside the legs.", "همان الگوی خم شدن از لگن با دمبل‌ها کنار پا."),
    _g("leg_curl", "hamstrings", "Seated Leg Curl", "پشت ران نشسته", "machine", "knee_flex",
       "Curl the pad under you with control; avoid lifting the hips.", "پد را کنترل‌شده به زیر بدن بکشید و لگن را بلند نکنید."),
    _g("hip_thrust", "glutes", "Hip Thrust", "هیپ تراست", "barbell", "bridge",
       "Upper back on a bench, drive hips up and squeeze the glutes; chin tucked.", "بالای کمر روی نیمکت؛ لگن را بالا ببرید و باسن را فشار دهید."),
    _g("cable_kickback", "glutes", "Cable Glute Kickback", "کیک‌بک کابل", "cable", "bridge",
       "Kick the leg back with a tight core without arching the back.", "پا را با شکم سفت به عقب ببرید و کمر را قوس ندهید."),
    _g("standing_calf", "calves", "Standing Calf Raise", "ساق ایستاده", "machine", "calf",
       "Full stretch at the bottom, rise high onto the toes, pause.", "پایین کشش کامل، بالا روی پنجه بلند شوید و مکث کنید."),
    _g("seated_calf", "calves", "Seated Calf Raise", "ساق نشسته", "machine", "calf",
       "Knees bent at 90°; raise heels with a slow tempo.", "زانوها ۹۰ درجه؛ پاشنه‌ها را آهسته بالا ببرید."),
    _g("cable_crunch", "core", "Cable Crunch", "کرانچ کابل", "cable", "crunch",
       "Kneel, curl your ribs toward your hips; do not pull with the arms.", "زانو بزنید و دنده‌ها را به لگن نزدیک کنید؛ با دست نکشید."),
    _g("hanging_knee_raise", "core", "Hanging Knee Raise", "بالا آوردن زانو آویزان", "bar", "crunch",
       "Hang from a bar and lift knees toward the chest without swinging.", "از میله آویزان شوید و زانوها را بدون تاب به سینه نزدیک کنید."),
    _g("pallof_press", "core", "Pallof Press", "پالوف پرس", "cable", "anti_rot",
       "Press the handle straight out and resist the cable's pull to rotate you.", "دسته را مستقیم به جلو فشار دهید و در برابر چرخش مقاومت کنید."),
]

GYM_BY_ID = {e["id"]: e for e in GYM_EXERCISES}


def substitutes(ex_id):
    """Other exercises for the same movement pattern, then the same muscle group."""
    ex = GYM_BY_ID[ex_id]
    same_pattern = [e["id"] for e in GYM_EXERCISES if e["sub"] == ex["sub"] and e["id"] != ex_id]
    same_group = [e["id"] for e in GYM_EXERCISES if e["group"] == ex["group"] and e["id"] != ex_id
                  and e["id"] not in same_pattern]
    return same_pattern + same_group


# Starter plans: name key -> {weekday: [(exercise_id, sets, reps)]} (0 = Monday). Users can edit everything.
TEMPLATES = {
    "plan_full3": {
        0: [("goblet_squat", 3, 10), ("db_bench", 3, 10), ("seated_row", 3, 10), ("lateral_raise", 2, 12), ("cable_crunch", 2, 12)],
        2: [("leg_press", 3, 10), ("machine_shoulder_press", 3, 10), ("lat_pulldown", 3, 10), ("db_curl", 2, 12), ("pushdown", 2, 12)],
        4: [("db_rdl", 3, 10), ("incline_db_press", 3, 10), ("db_row", 3, 10), ("standing_calf", 3, 12), ("pallof_press", 2, 10)],
    },
    "plan_upper_lower": {
        0: [("db_bench", 3, 10), ("lat_pulldown", 3, 10), ("ohp", 3, 10), ("db_curl", 2, 12), ("pushdown", 2, 12)],
        1: [("goblet_squat", 3, 10), ("db_rdl", 3, 10), ("hip_thrust", 3, 10), ("standing_calf", 3, 12)],
        3: [("incline_db_press", 3, 10), ("seated_row", 3, 10), ("lateral_raise", 3, 12), ("hammer_curl", 2, 12), ("overhead_ext", 2, 12)],
        4: [("leg_press", 3, 10), ("leg_curl", 3, 12), ("cable_kickback", 2, 12), ("seated_calf", 3, 12), ("hanging_knee_raise", 2, 10)],
    },
    "plan_ppl": {
        0: [("bench_press", 3, 8), ("incline_db_press", 3, 10), ("ohp", 3, 10), ("lateral_raise", 3, 12), ("pushdown", 3, 12)],
        1: [("lat_pulldown", 3, 10), ("seated_row", 3, 10), ("face_pull", 3, 12), ("db_curl", 3, 12), ("hammer_curl", 2, 12)],
        2: [("leg_press", 3, 10), ("db_rdl", 3, 10), ("leg_extension", 3, 12), ("leg_curl", 3, 12), ("standing_calf", 3, 12)],
    },
}
