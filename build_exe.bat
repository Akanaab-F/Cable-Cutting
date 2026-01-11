@echo off
echo Building Cable Cutting Optimizer Executable...
echo.

REM Check if virtual environment exists
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt

REM Clean previous builds
echo Cleaning previous builds...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist
if exist "__pycache__" rmdir /s /q __pycache__

REM Build executable
echo Building executable...
pyinstaller --clean cable_cutting_gui.spec

if exist "dist\CableCuttingOptimizer.exe" (
    echo.
    echo ========================================
    echo Build successful!
    echo ========================================
    echo Executable location: dist\CableCuttingOptimizer.exe
    echo.
    echo You can now share the entire 'dist' folder or just the .exe file.
    echo The executable is standalone and doesn't require Python to run.
    echo.
) else (
    echo.
    echo ========================================
    echo Build failed!
    echo ========================================
    echo Please check the error messages above.
    echo.
)

pause

