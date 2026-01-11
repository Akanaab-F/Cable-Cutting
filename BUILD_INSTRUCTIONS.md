# Building Standalone Executable

This guide explains how to build a standalone executable for the Cable Cutting Optimization Tool that can be shared with non-technical users.

## Prerequisites

- Python 3.8 or higher installed on your system
- Windows operating system (for .exe file)

## Building the Executable

### Option 1: Using the Build Script (Recommended)

1. **Open Command Prompt** in the project directory

2. **Run the build script:**
   ```batch
   build_exe.bat
   ```

   The script will:
   - Create a virtual environment (if it doesn't exist)
   - Install all required dependencies including PyInstaller
   - Build the executable
   - Place it in the `dist` folder

3. **Find your executable:**
   - Location: `dist\CableCuttingOptimizer.exe`
   - This is a standalone file that doesn't require Python to run

### Option 2: Manual Build

1. **Create and activate virtual environment:**
   ```batch
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```batch
   pip install -r requirements.txt
   ```

3. **Build the executable:**
   ```batch
   pyinstaller --clean cable_cutting_gui.spec
   ```

4. **Find your executable:**
   - Location: `dist\CableCuttingOptimizer.exe`

## Sharing the Executable

### Single File Distribution

The executable (`CableCuttingOptimizer.exe`) is a standalone file that includes:
- All Python dependencies
- All required libraries (pandas, openpyxl, pulp, tkinter)
- All project modules

**Users only need:**
- The `CableCuttingOptimizer.exe` file
- Their Excel input files

**No installation required!** Users can simply double-click the .exe file to run the application.

### Distribution Options

1. **Share just the .exe file** - Simplest option, single file
2. **Share the entire dist folder** - If you want to include any additional files

## File Size

The executable will be approximately 50-100 MB because it includes:
- Python runtime
- All libraries (pandas, openpyxl, pulp, tkinter)
- All project code

This is normal for PyInstaller executables.

## Troubleshooting

### If the build fails:

1. **Check Python version:**
   ```batch
   python --version
   ```
   Should be 3.8 or higher

2. **Update pip:**
   ```batch
   python -m pip install --upgrade pip
   ```

3. **Clean and rebuild:**
   ```batch
   rmdir /s /q build dist __pycache__
   pyinstaller --clean cable_cutting_gui.spec
   ```

### If the executable doesn't run:

1. **Check Windows Defender/Antivirus** - Sometimes flags new executables
2. **Run from Command Prompt** to see error messages:
   ```batch
   dist\CableCuttingOptimizer.exe
   ```

### If you need to see console output for debugging:

Edit `cable_cutting_gui.spec` and change:
```python
console=False,  # Change to True
```

Then rebuild.

## Notes

- The executable is built for Windows. For other platforms, you'll need to build on that platform.
- First run might be slightly slower as Windows scans the new executable.
- The executable is self-contained and doesn't modify the system registry or require admin rights.

