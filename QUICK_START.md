# Cable Cutting Optimization Tool - Quick Start Guide

## For End Users (Non-Technical)

### What You Need

1. **CableCuttingOptimizer.exe** - The application file
2. **Your Excel file** - The cable cutting plan with site data

### How to Use

1. **Double-click** `CableCuttingOptimizer.exe` to start the application

2. **Select Project Type:**
   - **MOD** - For MOD (Batch 2 Dynamic) projects
   - **4th Sector** - For 4th Sector projects
   - **MIMO** - For MIMO projects

3. **Select Your Input File:**
   - Click the "Browse..." button
   - Navigate to and select your Excel file

4. **Optional Settings:**
   - **Sheet Name:** Leave empty for auto-detection, or enter a specific sheet name
   - **Allowed Deviation:** Default is 1.0 meters (adjust if needed)

5. **Run Optimization:**
   - Click "Run Optimization" button
   - Wait for the process to complete (watch the status area)

6. **Get Results:**
   - The output Excel file will be saved in the same folder as your input file
   - Output file names:
     - MOD: `MOD_Cable_Cutting_Plan.xlsx`
     - 4th Sector: `4th_Sector_Cutting_Plan.xlsx`
     - MIMO: `MIMO_Cutting_Plan.xlsx`
   - Click "Open Output Folder" to view the results

### Input Excel File Requirements

Your Excel file should contain:
- **Site ID** column
- **Site Name** column
- **Total Requirement** column (in meters)
- **SBC** column (optional but recommended)

The tool will automatically detect the correct sheet if you have multiple sheets.

### Troubleshooting

**The application won't start:**
- Check if Windows Defender or antivirus is blocking it
- Try right-clicking and selecting "Run as administrator"

**Error messages:**
- Make sure your Excel file is not open in another program
- Check that your Excel file has the required columns (Site ID, Site Name, Total Requirement)
- Verify the file is a valid Excel file (.xlsx or .xls)

**Can't find output file:**
- Check the same folder where your input file is located
- Look for files named: `MOD_Cable_Cutting_Plan.xlsx`, `4th_Sector_Cutting_Plan.xlsx`, or `MIMO_Cutting_Plan.xlsx`

### Support

If you encounter any issues, contact your technical team with:
- Screenshot of any error messages
- The input Excel file you're trying to use
- Description of what you were trying to do

