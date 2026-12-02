@echo off
setlocal
cd /d "%~dp0"
call :findpython
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m PyInstaller --noconfirm NyangBam.spec
if errorlevel 1 goto failed
echo Ready: "%CD%\dist\NyangBam.exe"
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
py -3 -m venv .venv
if not errorlevel 1 exit /b 0
python -m venv .venv
exit /b %errorlevel%

:failed
echo Build failed.
exit /b 1
