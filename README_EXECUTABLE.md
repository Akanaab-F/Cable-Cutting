# Cable Cutting Optimization Tool - Executable Build

## Quick Summary

This project can now be built as a **standalone Windows executable** that can be shared with non-technical users. They won't need Python or any dependencies installed.

## Files Created for Building

1. **`cable_cutting_gui.spec`** - PyInstaller configuration file
2. **`build_exe.bat`** - Automated build script (recommended)
3. **`build_simple.bat`** - Alternative simple build script
4. **`BUILD_INSTRUCTIONS.md`** - Detailed build instructions
5. **`QUICK_START.md`** - User guide for end users

## How to Build (Quick Start)

1. **Double-click `build_exe.bat`** or run it from Command Prompt

2. **Wait for the build to complete** (takes 2-5 minutes)

3. **Find your executable:**
   - Location: `dist\CableCuttingOptimizer.exe`
   - Size: ~50-100 MB (includes everything)

4. **Share the .exe file** with your team - that's it!

## What Gets Built

- **Single standalone .exe file** - No installation needed
- **Includes all dependencies:**
  - Python runtime
  - pandas, openpyxl, pulp libraries
  - All project modules
  - Tkinter GUI framework

## For End Users

Users only need:
- The `CableCuttingOptimizer.exe` file
- Their Excel input files

**No Python installation required!**

See `QUICK_START.md` for user instructions.

## Build Requirements

- Python 3.8+ installed on your build machine
- Internet connection (for downloading PyInstaller on first build)

## Distribution

The executable is:
- ✅ Standalone (no dependencies)
- ✅ Portable (can run from USB drive)
- ✅ No installation required
- ✅ No admin rights needed
- ✅ Works on Windows 10/11

## File Size

The executable will be ~50-100 MB because it bundles:
- Python interpreter
- All libraries
- All project code

This is normal and expected for PyInstaller executables.

## Troubleshooting

If build fails:
1. Make sure Python is installed: `python --version`
2. Update pip: `python -m pip install --upgrade pip`
3. Check `BUILD_INSTRUCTIONS.md` for detailed troubleshooting

If executable doesn't run:
1. Check Windows Defender/Antivirus (may flag new executables)
2. Try running from Command Prompt to see errors
3. Make sure you're on Windows (executable is Windows-specific)

