@echo off
echo Android Mirroring Setup for Windows
echo ===================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://python.org
    pause
    exit /b 1
)

echo Python found. Setting up Android mirroring...
echo.

REM Run setup
python mirror.py --setup
if %errorlevel% neq 0 (
    echo Setup failed!
    pause
    exit /b 1
)

echo.
echo Setup complete!
echo.
echo Quick start:
echo 1. Connect your Android phone via USB
echo 2. Enable Developer options and USB debugging on phone
echo 3. Run: python mirror.py --tcpip
echo 4. Enable Bluetooth tethering on phone and pair with PC
echo 5. Double-click run_mirror.bat to start mirroring
echo.
echo For help: python mirror.py --help
echo.
echo After setup, you can simply double-click run_mirror.bat to start mirroring
echo without needing to use the command line.
pause
