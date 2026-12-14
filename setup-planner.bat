@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || goto failed
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"

echo Checking Python 3.11...
set "PLANNER_PYTHON_CHECK=import sys, sysconfig; sys.exit(sysconfig.get_platform() != 'win-amd64')"
py -3.11 -c "%PLANNER_PYTHON_CHECK%" >nul 2>&1
if not errorlevel 1 goto install_packages
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "tools\room3d\install_python.ps1"
if errorlevel 1 goto failed
set "PATH=%LOCALAPPDATA%\Programs\Python\Launcher;%PATH%"
py -3.11 -c "%PLANNER_PYTHON_CHECK%" || goto failed

:install_packages
echo Checking Python packages...
py -3.11 -m pip --version >nul 2>&1
if errorlevel 1 (
    py -3.11 -m ensurepip --user || goto failed
)
py -3.11 -m pip install --user --only-binary=:all: -r requirements.txt || goto failed
py -3.11 -c "import yaml, matplotlib.pyplot, olefile" || goto failed

echo Checking browser libraries...
py -3.11 tools\room3d\browser_assets.py || goto failed

echo.
echo Setup complete. Open start-planner.bat to start the planner.
pause
exit /b 0

:failed
echo.
echo Setup failed. See the error above and run setup-planner.bat again.
pause
exit /b 1
