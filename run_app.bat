@echo off
setlocal
cd /d "%~dp0"

set "VENV_DIR=.venv-win"
set "PYTHON="

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if %ERRORLEVEL% EQU 0 set "PYTHON=python"
)

if not defined PYTHON (
    echo Python 3 was not found. Install Python 3.11 or newer and add it to PATH.
    pause
    exit /b 1
)

if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo Creating Windows virtual environment...
    %PYTHON% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

echo Installing or updating dependencies...
"%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
"%VENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo WARNING: ffmpeg was not found on PATH.
    echo Audio and video conversion requires ffmpeg.
    echo Install it with: winget install -e --id Gyan.FFmpeg
)

if not exist ".env" (
    if exist ".env.example" copy ".env.example" ".env" >nul
    echo Add your Sarvam API key to .env before analyzing meetings.
)

echo Starting AI Video Assistant...
"%VENV_DIR%\Scripts\python.exe" -m streamlit run streamlit_app.py

pause
