# MuscleForge – Ultimate Fitness Simulator

An offline Windows desktop app (Python + PySide6) with home & gym workouts, a procedural 3D exercise simulator,
nutrition planner, progress dashboard, sleep/recovery tracking, English + Persian (RTL, Vazirmatn) UI and SQLite storage.

## Status – read this first
Built and tested in a Linux sandbox with **no network, no Windows, no PyInstaller, no Inno Setup**. Therefore:

| Item | State |
|---|---|
| Logic (DB, workout/nutrition/recovery engines, animations) | Unit-tested (`tests/test_core.py`) |
| UI code | Run only against a Qt *stub* (`tests/qt_stub.py`) + mypy + API audit. **Never run on real Qt.** Expect small visual/layout fixes on first launch. |
| `MuscleForge.exe`, `MuscleForge_Setup.exe` | **Not built.** Scripts are written (`packaging/build.bat`) but untested. |
| Vazirmatn font | Not bundled; `packaging/fetch_fonts.py` downloads it (SIL OFL). Falls back to Segoe UI/Tahoma. |

## Run from source (Windows, Python 3.10+)
```
pip install -r requirements.txt
python main.py          (or run_dev.bat)
python packaging\fetch_fonts.py   # optional but recommended: Vazirmatn
```
Tests: `python -m unittest tests.test_core tests.test_ui_smoke`

## Build the exe and installer
Install Python, PyInstaller (in requirements) and [Inno Setup 6](https://jrsoftware.org/isinfo.php), then:
```
packaging\build.bat
```
It fetches fonts, makes the icon, runs tests, builds `dist\MuscleForge.exe` (PyInstaller onefile, windowed) and
compiles `MuscleForge_Setup.exe` (desktop shortcut, custom icon, choose install directory).

## Architecture
```
core/      paths, SQLite (autosave, backup/restore), i18n (EN/FA, Persian digits, Jalali dates)
data/      exercises (25 home), gym (34), foods (accepted list + variety additions, avoid list), strings
engines/   workout (levels, progression, deload), nutrition, recovery, rig + animations (procedural 3D)
viewer3d/  renderer-independent scene/camera; PIL renderer for tests/previews
ui/        theme (QSS), kit widgets, native charts, viewer widget, pages/, splash, welcome, main window
packaging/ PyInstaller spec, Inno Setup script, font/icon helpers
docs/      user guides, previews (docs/previews)
```
Data lives in `%APPDATA%\MuscleForge` (override with env `MUSCLEFORGE_HOME`).

## Design decisions / deviations from the brief
- PySide6 instead of CustomTkinter (correct Persian shaping/RTL).
- 3D simulator skins the CC0 MakeHuman body (assets/models, built by tools/build_human.py) onto a procedural skeleton and rasterises it with numpy – no Three.js/Panda3D, no WebEngine.
- Charts are native QPainter widgets, not Matplotlib/Plotly (smaller exe, faster).

## Limitations
- The body mesh is real human geometry (MakeHuman, CC0), but the movement is hand-authored; joints can deform unnaturally in extreme positions.
- Animations are **stylised procedural motion, not motion capture and not biomechanically validated**. Minor foot clipping (~1 cm) remains; pike push-up and hollow hold are subtle.
- Gym demos use simplified equipment shapes; learn loaded lifts from a qualified coach, not from the animation.
- Food nutrition values are approximate. Not medical or dietetic advice; the nutrition engine never creates a calorie deficit.
- Persian translations were written by the author and should be reviewed by a native speaker.
- Onefile exe starts slower than a folder build (switch to onedir in `MuscleForge.spec` if desired).
