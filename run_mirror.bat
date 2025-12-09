@echo off
echo Android Screen Mirroring
echo =======================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://python.org
    pause
    exit /b 1
)

echo Starting Android screen mirroring...
echo Connecting to device and opening mirroring interface...
echo.

python mirror.py

echo.
echo Screen mirroring session ended.
pause