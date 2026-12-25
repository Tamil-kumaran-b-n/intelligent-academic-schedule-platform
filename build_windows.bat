@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo Intelligent Academic Schedule Platform - Build
echo ================================================

where py >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python launcher 'py' was not found.
    echo Install Python 3.11 or 3.12 for Windows and enable Add Python to PATH.
    pause
    exit /b 1
)

py -3 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

python -m PyInstaller --noconfirm --clean --windowed --onefile --name "Intelligent Academic Schedule Platform" --icon "Intelligent_Academic_Schedule_Icon.ico" --add-data "Intelligent_Academic_Schedule_Icon.ico;." --add-data "database\timetable.db;database" main.py
if errorlevel 1 goto :error

echo.
echo BUILD COMPLETE!
echo EXE location: dist\Intelligent Academic Schedule Platform.exe
echo Database location on the user's PC: %%APPDATA%%\Intelligent Academic Schedule Platform\timetable.db
echo.
echo Copy the EXE to a Windows 10/11 PC and test it there before presenting.
pause
exit /b 0

:error
echo.
echo BUILD FAILED. Read the error shown above, then try again.
pause
exit /b 1
