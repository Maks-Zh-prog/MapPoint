@echo off
setlocal
cd /d "%~dp0" || goto fail
if exist ".venv\Scripts\python.exe" goto check
where py >nul 2>nul || goto python
py -3 -c "import sys; sys.exit(sys.version_info < (3,10) or sys.maxsize < 2**32)" >nul 2>nul || goto python
py -3 -m venv .venv || goto fail
goto check
:python
python -c "import sys; sys.exit(sys.version_info < (3,10) or sys.maxsize < 2**32)" >nul 2>nul || goto missing
python -m venv .venv || goto fail
:check
".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,10) or sys.maxsize < 2**32)" || goto stale
if not exist ".venv\MapPoint-2.5.7.ready" goto install
".venv\Scripts\python.exe" -c "import numpy, scipy, PIL, PySide6.QtWidgets, PySide6.QtSvg" >nul 2>nul && goto run
:install
echo Installing MapPoint dependencies in the local .venv folder...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
echo ok>".venv\MapPoint-2.5.7.ready"
:run
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto fail
exit /b 0
:stale
echo The local Python environment is unusable. Extract the ZIP into a fresh folder.
goto fail
:missing
echo Please install 64-bit Python 3.12 or 3.13 with py or python on PATH.
:fail
echo MapPoint could not start. Check the message above and see README.md.
pause
exit /b 1
