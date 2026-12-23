@echo off
REM Build MuscleForge.exe and MuscleForge_Setup.exe on Windows 10/11.
REM Requires: Python 3.10+ on PATH, internet (first run), Inno Setup 6 (iscc.exe) for the installer.
setlocal
cd /d "%~dp0\.."

if not exist .venv ( python -m venv .venv || goto :fail )
call .venv\Scripts\activate.bat || goto :fail
python -m pip install --upgrade pip || goto :fail
pip install -r requirements.txt || goto :fail

python packaging\fetch_fonts.py
python packaging\make_icon.py || goto :fail

echo === running tests ===
python -m unittest tests.test_core || goto :fail
python -m unittest tests.test_ui_smoke
if errorlevel 1 echo WARNING: UI smoke test failed - please report the output above. Continuing the build.

echo === building MuscleForge.exe ===
pyinstaller packaging\MuscleForge.spec --noconfirm --clean || goto :fail

where iscc >nul 2>nul
if errorlevel 1 (
  if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" ( set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" ) else ( goto :noinno )
) else ( set "ISCC=iscc" )
echo === building installer ===
"%ISCC%" packaging\installer.iss || goto :fail
echo.
echo DONE:  dist\MuscleForge.exe   dist\MuscleForge_Setup.exe
exit /b 0

:noinno
echo Inno Setup 6 not found - install it from https://jrsoftware.org/isinfo.php to build MuscleForge_Setup.exe
echo MuscleForge.exe was built: dist\MuscleForge.exe
exit /b 0

:fail
echo BUILD FAILED
exit /b 1
