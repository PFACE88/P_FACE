"""Food database built from the user's accepted-food list.

Values are APPROXIMATE typical figures per 100 g of the food as normally eaten (cooked where relevant),
rounded from general food-composition references. They are for planning, not for medical use.
Fields: kcal, protein, carbs, fat, fiber (g), calcium, iron (mg).
`group` is used for substitutions. `unit` = typical portion in grams for the UI.
"""


def _f(id, en, fa, kcal, p, c, f, fib, ca, fe, group, portion=100):
    return dict(id=id, name_en=en, name_fa=fa, kcal=kcal, protein=p, carbs=c, fat=f, fiber=fib,
                calcium=ca, iron=fe, group=group, portion=portion, custom=False)


FOODS = [
    _f("chicken", "Chicken (cooked)", "مرغ (پخته)", 165, 31.0, 0.0, 3.6, 0.0, 15, 1.0, "meat", 120),
    _f("beef", "Beef (cooked, lean)", "گوشت گاو (پخته)", 250, 26.0, 0.0, 15.0, 0.0, 18, 2.6, "meat", 120),
    _f("fried_egg", "Fried egg", "تخم‌مرغ نیمرو", 196, 13.6, 0.8, 14.8, 0.0, 55, 1.9, "egg", 50),
    _f("omelet", "Omelet", "املت", 154, 10.6, 0.6, 11.7, 0.0, 63, 1.7, "egg", 120),
    _f("rice", "Rice (cooked)", "برنج (پخته)", 130, 2.7, 28.0, 0.3, 0.4, 10, 0.2, "carb", 200),
    _f("bread", "Bread", "نان", 265, 9.0, 49.0, 3.2, 2.7, 150, 3.0, "carb", 60),
    _f("pasta", "Pasta (cooked)", "پاستا (پخته)", 158, 5.8, 31.0, 0.9, 1.8, 7, 1.3, "carb", 200),
    _f("potato", "Potato (boiled)", "سیب‌زمینی (آب‌پز)", 87, 1.9, 20.0, 0.1, 1.8, 5, 0.3, "carb", 200),
    _f("milk", "Milk", "شیر", 61, 3.2, 4.8, 3.3, 0.0, 113, 0.0, "dairy", 250),
    _f("yogurt", "Yogurt (plain)", "ماست", 61, 3.5, 4.7, 3.3, 0.0, 121, 0.1, "dairy", 150),
    _f("cheese", "Cheese", "پنیر", 264, 14.0, 4.0, 21.0, 0.0, 493, 0.7, "dairy", 40),
    _f("doogh", "Doogh", "دوغ", 33, 1.7, 2.5, 1.7, 0.0, 60, 0.0, "dairy", 250),
    _f("beans", "Beans (cooked)", "لوبیا (پخته)", 127, 8.7, 22.8, 0.5, 6.4, 35, 2.9, "legume", 150),
    _f("lentils", "Lentils (cooked)", "عدس (پخته)", 116, 9.0, 20.0, 0.4, 7.9, 19, 3.3, "legume", 150),
    _f("chickpeas", "Chickpeas (cooked)", "نخود (پخته)", 164, 8.9, 27.4, 2.6, 7.6, 49, 2.9, "legume", 150),
    _f("walnuts", "Walnuts", "گردو", 654, 15.2, 13.7, 65.2, 6.7, 98, 2.9, "nut", 30),
    _f("almonds", "Almonds", "بادام", 579, 21.2, 21.6, 49.9, 12.5, 269, 3.7, "nut", 30),
    _f("pistachios", "Pistachios", "پسته", 560, 20.2, 27.2, 45.3, 10.3, 105, 3.9, "nut", 30),
    _f("honey", "Honey", "عسل", 304, 0.3, 82.4, 0.0, 0.2, 6, 0.4, "sweet", 20),
    _f("pomegranate", "Pomegranate", "انار", 83, 1.7, 18.7, 1.2, 4.0, 10, 0.3, "fruit", 150),
    _f("watermelon", "Watermelon", "هندوانه", 30, 0.6, 7.6, 0.2, 0.4, 7, 0.2, "fruit", 300),
    _f("green_apple", "Green apple", "سیب سبز", 58, 0.4, 13.6, 0.4, 2.8, 6, 0.1, "fruit", 180),
    _f("cantaloupe", "Cantaloupe", "طالبی", 34, 0.8, 8.2, 0.2, 0.9, 9, 0.2, "fruit", 250),
    _f("pizza", "Pizza", "پیتزا", 266, 11.0, 33.0, 10.0, 2.3, 188, 2.5, "meal", 150),
    _f("burger", "Burger", "همبرگر", 250, 13.0, 24.0, 11.0, 1.2, 80, 2.2, "meal", 200),
    _f("lasagna", "Lasagna", "لازانیا", 135, 8.0, 12.0, 6.0, 1.0, 100, 1.0, "meal", 250),
]

BY_ID = {f["id"]: f for f in FOODS}

# Foods the user does not want. Shown in the UI so the user can see what is excluded; never auto-planned.
AVOID = [
    ("Fish", "ماهی"), ("Canned tuna", "کنسرو تن"), ("Most fruits", "بیشتر میوه‌ها"),
    ("Disliked vegetables", "سبزیجات مورد نفرت"), ("Eggplant", "بادمجان"), ("Green peas", "نخود سبز"),
    ("Corn", "ذرت"), ("Boiled eggs", "تخم‌مرغ آب‌پز"), ("Scrambled eggs", "تخم‌مرغ همزده"),
    ("Soups", "سوپ و آش"), ("Dates", "خرما"), ("Raisins", "کشمش"), ("Foods that cause nausea", "غذاهای تهوع‌آور"),
]

SLOTS = ["breakfast", "snack1", "lunch", "snack2", "dinner", "snack3"]
SLOT_SHARE = {"breakfast": 0.22, "snack1": 0.09, "lunch": 0.30, "snack2": 0.10, "dinner": 0.23, "snack3": 0.06}

# Seven-day templates: day -> slot -> [(food_id, grams)]. Grams are scaled to the energy target later.
TEMPLATES = {
    "breakfast": [
        [("omelet", 150), ("bread", 70), ("cheese", 40), ("milk", 250)],
        [("fried_egg", 100), ("bread", 70), ("cheese", 40), ("honey", 15), ("milk", 200)],
        [("bread", 80), ("cheese", 50), ("walnuts", 20), ("yogurt", 150), ("honey", 15)],
        [("omelet", 150), ("potato", 150), ("bread", 60), ("doogh", 250)],
        [("fried_egg", 100), ("bread", 70), ("cheese", 40), ("milk", 250)],
        [("yogurt", 200), ("honey", 20), ("almonds", 25), ("bread", 60)],
        [("omelet", 150), ("bread", 80), ("walnuts", 20), ("milk", 250)],
    ],
    "snack1": [
        [("green_apple", 180), ("walnuts", 20)], [("yogurt", 150), ("honey", 15)], [("almonds", 30), ("pomegranate", 120)],
        [("milk", 250), ("bread", 40)], [("cantaloupe", 250), ("pistachios", 20)], [("green_apple", 180), ("cheese", 30)],
        [("yogurt", 150), ("walnuts", 20)],
    ],
    "lunch": [
        [("rice", 250), ("chicken", 150), ("yogurt", 120)],
        [("pasta", 250), ("beef", 100), ("doogh", 250)],
        [("rice", 250), ("lentils", 150), ("yogurt", 120), ("chicken", 80)],
        [("lasagna", 300), ("yogurt", 100)],
        [("rice", 250), ("beef", 120), ("doogh", 250)],
        [("potato", 250), ("chicken", 150), ("bread", 50), ("yogurt", 120)],
        [("rice", 250), ("beans", 150), ("chicken", 90), ("doogh", 250)],
    ],
    "snack2": [
        [("watermelon", 300), ("cheese", 30), ("bread", 30)], [("pistachios", 25), ("pomegranate", 120)],
        [("milk", 250), ("almonds", 25)], [("cantaloupe", 250), ("yogurt", 100)],
        [("walnuts", 25), ("green_apple", 180)], [("yogurt", 150), ("honey", 15)], [("doogh", 250), ("almonds", 25)],
    ],
    "dinner": [
        [("chicken", 150), ("potato", 200), ("bread", 50), ("yogurt", 100)],
        [("rice", 220), ("chickpeas", 150), ("beef", 80), ("doogh", 250)],
        [("burger", 200), ("potato", 150), ("milk", 200)],
        [("omelet", 180), ("bread", 80), ("cheese", 40), ("pomegranate", 100)],
        [("pizza", 250), ("yogurt", 100)],
        [("pasta", 250), ("chicken", 130), ("cheese", 30)],
        [("rice", 220), ("lentils", 150), ("beef", 80), ("yogurt", 100)],
    ],
    "snack3": [
        [("milk", 250)], [("yogurt", 150), ("honey", 10)], [("almonds", 20), ("milk", 200)], [("cheese", 30), ("bread", 30)],
        [("milk", 250), ("honey", 10)], [("walnuts", 20), ("yogurt", 100)], [("doogh", 250)],
    ],
}
