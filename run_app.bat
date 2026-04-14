@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
pushd "%SCRIPT_DIR%" >nul

if not exist ".venv\Scripts\activate.bat" (
    echo Virtual environment not found at ".venv\Scripts\activate.bat".
    echo Create it first with:
    echo   python -m venv .venv
    echo   .venv\Scripts\Activate.ps1
    echo   python -m pip install -r requirements.txt
    popd >nul
    exit /b 1
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo Failed to activate the virtual environment.
    popd >nul
    exit /b 1
)

python "main.py" %*
set "APP_EXIT_CODE=%ERRORLEVEL%"

popd >nul
exit /b %APP_EXIT_CODE%
