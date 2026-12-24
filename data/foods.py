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
    # --- added for variety (never anything on the avoid list); each can be switched off in the app
    _f("turkey", "Turkey (cooked)", "بوقلمون (پخته)", 160, 29.0, 0.0, 4.0, 0.0, 15, 1.4, "meat", 120),
    _f("lamb", "Lamb (cooked)", "گوشت گوسفند (پخته)", 258, 25.5, 0.0, 17.0, 0.0, 17, 1.9, "meat", 110),
    _f("joojeh", "Chicken kebab (joojeh)", "جوجه‌کباب", 175, 29.0, 1.0, 6.0, 0.0, 20, 1.1, "meat", 150),
    _f("koobideh", "Koobideh kebab", "کباب کوبیده", 250, 18.0, 3.0, 18.0, 0.3, 20, 2.2, "meat", 130),
    _f("meatballs", "Meatballs", "کوفته‌قلقلی", 215, 17.0, 7.0, 13.0, 0.6, 30, 2.1, "meat", 130),
    _f("kotlet", "Kotlet (meat patty)", "کتلت", 230, 13.0, 15.0, 13.0, 1.4, 25, 1.8, "meal", 150),
    _f("schnitzel", "Chicken schnitzel", "شنیسل مرغ", 260, 20.0, 15.0, 13.0, 0.8, 20, 1.2, "meal", 150),
    _f("wrap", "Chicken wrap", "رپ مرغ", 220, 14.0, 24.0, 8.0, 1.6, 60, 1.6, "meal", 200),
    _f("macaroni", "Macaroni with meat sauce", "ماکارونی با گوشت", 165, 8.0, 21.0, 5.0, 1.6, 20, 1.4, "meal", 280),
    _f("sangak", "Sangak bread", "نان سنگک", 260, 9.5, 52.0, 1.5, 4.5, 30, 3.0, "carb", 80),
    _f("oats", "Oats (dry)", "جو دوسر (خشک)", 379, 13.0, 67.0, 6.5, 10.0, 52, 4.3, "carb", 50),
    _f("bulgur", "Bulgur (cooked)", "بلغور (پخته)", 83, 3.1, 18.6, 0.2, 4.5, 10, 1.0, "carb", 200),
    _f("mashed_potato", "Mashed potato", "پوره سیب‌زمینی", 105, 2.0, 16.0, 4.0, 1.4, 25, 0.3, "carb", 200),
    _f("rice_pudding", "Rice pudding (shir berenj)", "شیربرنج", 110, 3.2, 18.0, 2.8, 0.2, 100, 0.2, "dairy", 250),
    _f("cream_cheese", "Cream cheese", "پنیر خامه‌ای", 300, 6.0, 4.0, 29.0, 0.0, 90, 0.2, "dairy", 40),
    _f("chocolate_milk", "Chocolate milk", "شیرکاکائو", 80, 3.3, 11.0, 2.5, 0.5, 110, 0.3, "dairy", 250),
    _f("ice_cream", "Ice cream", "بستنی", 207, 3.5, 24.0, 11.0, 0.5, 128, 0.1, "sweet", 100),
    _f("hazelnuts", "Hazelnuts", "فندق", 628, 15.0, 16.7, 60.8, 9.7, 114, 4.7, "nut", 30),
    _f("cashews", "Cashews", "بادام هندی", 553, 18.2, 30.2, 43.9, 3.3, 37, 6.7, "nut", 30),
    _f("peanut_butter", "Peanut butter", "کره بادام‌زمینی", 590, 25.0, 20.0, 50.0, 6.0, 45, 1.9, "nut", 25),
    _f("tahini", "Tahini (ardeh)", "ارده", 595, 17.0, 21.0, 54.0, 9.3, 426, 9.0, "nut", 25),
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

# Meal options per slot: each is [(food_id, grams)]. Grams are scaled to the energy target later.
# Vegetables are deliberately left out because the disliked ones were not listed individually.
TEMPLATES = {
    "breakfast": [
        [("omelet", 150), ("sangak", 80), ("milk", 200)],
        [("fried_egg", 100), ("bread", 70), ("cheese", 30)],
        [("sangak", 90), ("cheese", 50), ("walnuts", 20), ("milk", 200)],
        [("oats", 60), ("milk", 250), ("honey", 15), ("almonds", 15)],
        [("bread", 80), ("tahini", 30), ("honey", 20), ("milk", 200)],
        [("bread", 80), ("peanut_butter", 30), ("green_apple", 150), ("milk", 250)],
        [("rice_pudding", 350), ("pistachios", 20)],
        [("yogurt", 200), ("oats", 45), ("honey", 15), ("hazelnuts", 20)],
        [("bread", 80), ("cream_cheese", 40), ("honey", 15), ("chocolate_milk", 250)],
        [("omelet", 160), ("potato", 150), ("bread", 50)],
        [("sangak", 90), ("cheese", 40), ("cantaloupe", 200), ("walnuts", 20)],
        [("fried_egg", 100), ("sangak", 80), ("yogurt", 150)],
    ],
    "snack1": [
        [("green_apple", 180), ("walnuts", 20)],
        [("yogurt", 150), ("honey", 15)],
        [("almonds", 30), ("pomegranate", 120)],
        [("chocolate_milk", 250)],
        [("cantaloupe", 250), ("pistachios", 20)],
        [("green_apple", 160), ("peanut_butter", 25)],
        [("hazelnuts", 25), ("milk", 200)],
        [("watermelon", 300), ("cheese", 30)],
        [("cashews", 30), ("pomegranate", 100)],
        [("bread", 40), ("cream_cheese", 30)],
        [("yogurt", 150), ("cashews", 20)],
        [("ice_cream", 100), ("almonds", 15)],
    ],
    "lunch": [
        [("rice", 250), ("joojeh", 160), ("yogurt", 100)],
        [("rice", 250), ("koobideh", 130)],
        [("macaroni", 380), ("yogurt", 100)],
        [("rice", 230), ("beans", 120), ("lamb", 90)],
        [("rice", 230), ("lentils", 130), ("chicken", 90), ("yogurt", 100)],
        [("lasagna", 380), ("green_apple", 100)],
        [("bulgur", 250), ("turkey", 150), ("yogurt", 120)],
        [("mashed_potato", 250), ("meatballs", 150), ("bread", 40)],
        [("pasta", 250), ("chicken", 130), ("cheese", 25)],
        [("rice", 250), ("beef", 120)],
        [("schnitzel", 170), ("potato", 200), ("bread", 40)],
        [("rice", 220), ("chickpeas", 130), ("lamb", 80)],
        [("bread", 80), ("kotlet", 200), ("yogurt", 120)],
        [("rice", 230), ("turkey", 140), ("pomegranate", 100)],
    ],
    "snack2": [
        [("watermelon", 300), ("cheese", 30), ("sangak", 30)],
        [("pistachios", 25), ("pomegranate", 120)],
        [("milk", 250), ("hazelnuts", 20)],
        [("cantaloupe", 250), ("yogurt", 100)],
        [("cashews", 30), ("green_apple", 150)],
        [("rice_pudding", 200)],
        [("bread", 50), ("peanut_butter", 20)],
        [("sangak", 50), ("tahini", 20), ("honey", 10)],
        [("ice_cream", 100), ("pistachios", 15)],
        [("yogurt", 150), ("oats", 30), ("honey", 10)],
        [("doogh", 250), ("almonds", 25)],
        [("bread", 40), ("cream_cheese", 30), ("cantaloupe", 150)],
    ],
    "dinner": [
        [("chicken", 150), ("potato", 220), ("bread", 50)],
        [("burger", 230), ("potato", 120)],
        [("pizza", 300)],
        [("wrap", 300), ("yogurt", 100)],
        [("kotlet", 180), ("sangak", 70), ("yogurt", 100)],
        [("omelet", 180), ("bread", 80), ("cheese", 30)],
        [("sangak", 90), ("beans", 200), ("cheese", 30)],
        [("pasta", 220), ("meatballs", 140)],
        [("turkey", 140), ("mashed_potato", 250), ("bread", 40)],
        [("lentils", 200), ("bread", 70), ("walnuts", 15), ("yogurt", 120)],
        [("joojeh", 150), ("sangak", 80), ("yogurt", 100)],
        [("schnitzel", 160), ("bread", 60), ("yogurt", 100)],
        [("bulgur", 230), ("chicken", 140)],
        [("koobideh", 130), ("sangak", 90), ("doogh", 250)],
    ],
    "snack3": [
        [("milk", 250)],
        [("yogurt", 150), ("honey", 10)],
        [("almonds", 20), ("milk", 200)],
        [("rice_pudding", 150)],
        [("chocolate_milk", 200)],
        [("walnuts", 20), ("yogurt", 100)],
        [("cheese", 30), ("bread", 30)],
        [("cashews", 25)],
        [("green_apple", 150)],
        [("doogh", 250)],
    ],
}

# Most times one food may appear in a week (foods not listed are limited to 4).
WEEKLY_CAP = {"bread": 7, "sangak": 6, "milk": 6, "yogurt": 7, "rice": 5, "walnuts": 4, "honey": 3, "chicken": 3,
              "beef": 2, "lamb": 2, "koobideh": 1, "doogh": 2, "pizza": 1, "burger": 1, "lasagna": 1, "kotlet": 1,
              "schnitzel": 1, "wrap": 1, "macaroni": 1, "ice_cream": 1, "omelet": 3, "fried_egg": 2, "cheese": 4}
