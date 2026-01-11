@echo off
REM Simple one-command build script
REM This creates a single-file executable

echo Building Cable Cutting Optimizer...
echo.

REM Activate venv if it exists
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
)

REM Build single-file executable using spec file
pyinstaller --clean cable_cutting_gui.spec

if exist "dist\CableCuttingOptimizer.exe" (
    echo.
    echo SUCCESS! Executable created: dist\CableCuttingOptimizer.exe
) else (
    echo.
    echo Build failed. Check errors above.
)

pause

