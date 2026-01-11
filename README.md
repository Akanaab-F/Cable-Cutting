# Cable Cutting Optimization Tool

A user-friendly GUI application for optimizing cable cutting plans across multiple project types (MOD, 4th Sector, and MIMO). The tool minimizes waste and groups cables by SBC (Site Base Controller) for efficient drum utilization.

## Features

- **Three Project Types Supported:**
  - **MOD** - Batch 2 Dynamic optimization
  - **4th Sector** - 2 runs per site optimization
  - **MIMO** - 3 runs per site optimization

- **User-Friendly GUI:**
  - Simple file browser for input Excel files
  - Auto-detection of Excel sheets
  - Real-time status updates
  - Progress indicators

- **SBC-Focused Optimization:**
  - Groups cables by SBC for better organization
  - Minimizes waste across 500m cable drums
  - Generates comprehensive Excel reports

## Quick Start

### For End Users (Non-Technical)

1. **Download the executable:**
   - Get `CableCuttingOptimizer.exe` from the [Releases](../../releases) page
   - No installation required!

2. **Run the application:**
   - Double-click `CableCuttingOptimizer.exe`
   - Select your project type
   - Browse and select your Excel input file
   - Click "Run Optimization"

3. **Get results:**
   - Output Excel file saved in the same folder as input
   - Click "Open Output Folder" to view results

See [QUICK_START.md](QUICK_START.md) for detailed user instructions.

### For Developers

#### Prerequisites

- Python 3.8 or higher
- Windows OS (for building executable)

#### Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd CABLE
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the GUI:**
   ```bash
   python cable_cutting_gui.py
   ```

#### Building Standalone Executable

To create a standalone executable for distribution:

1. **Run the build script:**
   ```bash
   build_exe.bat
   ```

2. **Find the executable:**
   - Location: `dist\CableCuttingOptimizer.exe`
   - This is a standalone file (~50-100 MB) that includes everything

See [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md) for detailed build instructions.

## Input File Format

Your Excel file should contain the following columns:

- **Site ID** - Unique identifier for each site
- **Site Name** - Name of the site
- **Total Requirement** - Total cable requirement in meters
- **SBC** - Site Base Controller (optional but recommended)

The tool automatically detects the correct sheet if your Excel file has multiple sheets.

## Output Files

The tool generates comprehensive Excel reports with multiple sheets:

- **Sites** - List of all sites with requirements
- **Heuristic_SBC** - Detailed cutting assignments
- **Heuristic_SBC_Drums** - Remaining capacity per drum
- **Plan_Overview** - Per-site summary
- **Summary** - Overall statistics
- **SBC_Drum_Stats** - Statistics per SBC
- **SBC_Drum_Map** - Mapping of SBCs to drums

Output file names:
- MOD: `MOD_Cable_Cutting_Plan.xlsx`
- 4th Sector: `4th_Sector_Cutting_Plan.xlsx`
- MIMO: `MIMO_Cutting_Plan.xlsx`

## Project Structure

```
CABLE/
├── cable_cutting_gui.py          # Main GUI application
├── MOD_cutting_plan.py           # MOD optimization script
├── fourth_sector_cutting_plan.py # 4th Sector optimization script
├── mimo_cutting_plan.py          # MIMO optimization script
├── optimize_cable_cutting.py     # Core optimization engine
├── requirements.txt              # Python dependencies
├── cable_cutting_gui.spec       # PyInstaller configuration
├── build_exe.bat                 # Build script
└── README.md                     # This file
```

## Dependencies

- **pandas** - Data manipulation and Excel I/O
- **openpyxl** - Excel file reading/writing
- **pulp** - Linear programming (optional, for advanced optimization)
- **tkinter** - GUI framework (included with Python)

## Usage Examples

### Command Line (for developers)

```bash
# MOD optimization
python MOD_cutting_plan.py

# 4th Sector optimization
python fourth_sector_cutting_plan.py

# MIMO optimization
python mimo_cutting_plan.py
```

### GUI Application

1. Launch `CableCuttingOptimizer.exe` (or run `python cable_cutting_gui.py`)
2. Select project type
3. Browse for input Excel file
4. (Optional) Specify sheet name
5. (Optional) Adjust allowed deviation
6. Click "Run Optimization"
7. View results in output folder

## Configuration

Default settings (can be modified in each script):
- **Allowed Deviation:** 1.0 meters
- **Drum Capacity:** 500 meters
- **Sheet Name:** Auto-detect (or specify manually)

## Troubleshooting

### Common Issues

**Application won't start:**
- Check Windows Defender/Antivirus settings
- Try running as administrator

**Excel file errors:**
- Ensure file is not open in another program
- Verify required columns exist (Site ID, Site Name, Total Requirement)
- Check file format (.xlsx or .xls)

**Build errors:**
- Ensure Python 3.8+ is installed
- Update pip: `python -m pip install --upgrade pip`
- Check [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md) for details

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

[Specify your license here]

## Support

For issues or questions:
- Check the [QUICK_START.md](QUICK_START.md) guide
- Review [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md) for build issues
- Open an issue on GitHub

## Acknowledgments

Built for efficient cable cutting optimization across multiple project types.
