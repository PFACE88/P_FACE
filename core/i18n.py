"""Localization: English and Persian (RTL). Missing keys fall back to English, then the key."""
from datetime import date

from data.strings import STRINGS

LANGS = {"en": "English", "fa": "فارسی"}
RTL = {"fa"}

_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


class I18n:
    def __init__(self, lang="en"):
        self.lang = lang if lang in LANGS else "en"

    def set_lang(self, lang):
        if lang in LANGS:
            self.lang = lang

    @property
    def rtl(self):
        return self.lang in RTL

    def t(self, key, **kw):
        text = STRINGS.get(self.lang, {}).get(key) or STRINGS["en"].get(key) or key
        return text.format(**kw) if kw else text

    def pick(self, d, field="name"):
        """Pick the localized field from a dict like {'name_en':..., 'name_fa':...}."""
        return d.get(f"{field}_{self.lang}") or d.get(f"{field}_en") or ""

    def num(self, value, decimals=0):
        s = f"{value:.{decimals}f}" if isinstance(value, float) or decimals else str(value)
        return s.translate(_PERSIAN_DIGITS) if self.lang == "fa" else s

    def weekday_names(self):
        return [self.t(f"wd{i}") for i in range(7)]

    def fmt_date(self, d: date):
        if self.lang == "fa":
            y, m, dd = gregorian_to_jalali(d.year, d.month, d.day)
            return f"{y:04d}/{m:02d}/{dd:02d}".translate(_PERSIAN_DIGITS)
        return d.isoformat()


def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd
