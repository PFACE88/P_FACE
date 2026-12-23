"""Download the Vazirmatn font (SIL Open Font License) into assets/fonts so it is bundled with the app.

Run once on a machine with internet access:  python packaging/fetch_fonts.py
"""
import sys
import urllib.request
from pathlib import Path

VERSION = "v33.003"
FILES = ["Vazirmatn-Regular.ttf", "Vazirmatn-Medium.ttf", "Vazirmatn-SemiBold.ttf", "Vazirmatn-Bold.ttf", "Vazirmatn-ExtraBold.ttf"]
BASES = [
    f"https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@{VERSION}/fonts/ttf/",
    f"https://raw.githubusercontent.com/rastikerdar/vazirmatn/{VERSION}/fonts/ttf/",
]
DEST = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    ok = 0
    for name in FILES:
        target = DEST / name
        if target.exists() and target.stat().st_size > 50_000:
            ok += 1
            continue
        for base in BASES:
            try:
                data = urllib.request.urlopen(base + name, timeout=60).read()
                if len(data) < 50_000:
                    raise ValueError("file too small")
                target.write_bytes(data)
                print("downloaded", name)
                ok += 1
                break
            except Exception as exc:
                print(f"  {base}{name}: {exc}")
        else:
            print("FAILED:", name)
    (DEST / "OFL-NOTICE.txt").write_text(
        "Vazirmatn is copyright The Vazirmatn Project Authors (https://github.com/rastikerdar/vazirmatn)\n"
        "and is licensed under the SIL Open Font License 1.1 (https://openfontlicense.org).\n", encoding="utf-8")
    if ok < len(FILES):
        print("Some fonts are missing - the app will fall back to Segoe UI/Tahoma (both support Persian).")
        return 1
    print("All fonts ready in", DEST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
