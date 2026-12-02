@echo off
setlocal
cd /d "%~dp0"
if exist "dist\NyangBam-scarf.exe" (
  start "" "dist\NyangBam-scarf.exe"
  exit /b 0
)
if exist "dist\NyangBam.exe" (
  start "" "dist\NyangBam.exe"
  exit /b 0
)
if exist "dist\NyangBam-emoji.exe" (
  start "" "dist\NyangBam-emoji.exe"
  exit /b 0
)
if exist "dist\NyangBam-wardrobe.exe" (
  start "" "dist\NyangBam-wardrobe.exe"
  exit /b 0
)
call :findpython
if errorlevel 1 goto failed
.venv\Scripts\python.exe -B -c "import PySide6.QtWidgets" 2>nul
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
start "" ".venv\Scripts\pythonw.exe" -B main.py
exit /b 0

:findpython
if exist ".venv\Scripts\python.exe" exit /b 0
if defined NYANGBAM_PYTHON (
  "%NYANGBAM_PYTHON%" -m venv .venv
  if not errorlevel 1 exit /b 0
)
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
  "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" -m venv .venv
  if not errorlevel 1 exit /b 0
)
py -3.11 -m venv .venv
if not errorlevel 1 exit /b 0
py -3 -m venv .venv
if not errorlevel 1 exit /b 0
python -m venv .venv
exit /b %errorlevel%

:failed
echo Could not start NyangBam. Use the packaged EXE or install Python 3.11+.
pause
exit /b 1
