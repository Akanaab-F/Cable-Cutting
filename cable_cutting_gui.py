"""
Cable Cutting Optimization GUI
A user-friendly interface for running cable cutting optimization scripts.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import traceback
from pathlib import Path

# Import project-specific modules
import fourth_sector_cutting_plan
import mimo_cutting_plan
import MOD_cutting_plan


class CableCuttingGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Cable Cutting Optimization Tool")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        # Variables
        self.project_type = tk.StringVar(value="mod")
        self.input_file_path = tk.StringVar()
        self.sheet_name = tk.StringVar()
        self.allowed_deviation = tk.DoubleVar(value=1.0)
        self.is_running = False
        self.output_file_path = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Cable Cutting Optimization", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Project Type Selection
        ttk.Label(main_frame, text="Project Type:", font=("Arial", 10, "bold")).grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        
        project_frame = ttk.Frame(main_frame)
        project_frame.grid(row=1, column=1, columnspan=2, sticky=tk.W, pady=5)
        
        ttk.Radiobutton(project_frame, text="MOD (Batch 2 Dynamic)", 
                       variable=self.project_type, value="mod").grid(row=0, column=0, sticky=tk.W, padx=10)
        ttk.Radiobutton(project_frame, text="4th Sector", 
                       variable=self.project_type, value="4th_sector").grid(row=0, column=1, sticky=tk.W, padx=10)
        ttk.Radiobutton(project_frame, text="MIMO", 
                       variable=self.project_type, value="mimo").grid(row=0, column=2, sticky=tk.W, padx=10)
        
        # Input File Selection
        ttk.Label(main_frame, text="Input Excel File:", font=("Arial", 10, "bold")).grid(
            row=2, column=0, sticky=tk.W, pady=5
        )
        
        file_frame = ttk.Frame(main_frame)
        file_frame.grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        file_frame.columnconfigure(0, weight=1)
        
        self.file_entry = ttk.Entry(file_frame, textvariable=self.input_file_path, state="readonly")
        self.file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        ttk.Button(file_frame, text="Browse...", command=self.browse_file).grid(row=0, column=1)
        
        # Sheet Name (Optional)
        ttk.Label(main_frame, text="Sheet Name (Optional):", font=("Arial", 10)).grid(
            row=3, column=0, sticky=tk.W, pady=5
        )
        sheet_entry = ttk.Entry(main_frame, textvariable=self.sheet_name, width=30)
        sheet_entry.grid(row=3, column=1, sticky=tk.W, pady=5)
        ttk.Label(main_frame, text="(Leave empty for auto-detect)", 
                 font=("Arial", 8), foreground="gray").grid(row=3, column=2, sticky=tk.W, padx=5)
        
        # Allowed Deviation
        ttk.Label(main_frame, text="Allowed Deviation (m):", font=("Arial", 10)).grid(
            row=4, column=0, sticky=tk.W, pady=5
        )
        deviation_spin = ttk.Spinbox(main_frame, from_=0.0, to=10.0, increment=0.1, 
                                    textvariable=self.allowed_deviation, width=10)
        deviation_spin.grid(row=4, column=1, sticky=tk.W, pady=5)
        ttk.Label(main_frame, text="(Default: 1.0 m)", 
                 font=("Arial", 8), foreground="gray").grid(row=4, column=2, sticky=tk.W, padx=5)
        
        # Run Button
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=20)
        self.run_button = ttk.Button(button_frame, text="Run Optimization", 
                                     command=self.run_optimization, state="normal")
        self.run_button.grid(row=0, column=0, padx=5)
        
        self.open_folder_button = ttk.Button(button_frame, text="Open Output Folder", 
                                             command=self.open_output_folder, state="disabled")
        self.open_folder_button.grid(row=0, column=1, padx=5)
        
        # Status/Output Area
        ttk.Label(main_frame, text="Status:", font=("Arial", 10, "bold")).grid(
            row=6, column=0, sticky=(tk.W, tk.N), pady=5
        )
        
        self.status_text = scrolledtext.ScrolledText(main_frame, height=15, width=80, 
                                                     wrap=tk.WORD, state="disabled")
        self.status_text.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        main_frame.rowconfigure(7, weight=1)
        
        # Progress Bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select Input Excel File",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if filename:
            self.input_file_path.set(filename)
            self.log_status(f"Selected file: {os.path.basename(filename)}")
    
    def open_output_folder(self):
        """Open the output folder in file explorer"""
        if self.output_file_path and os.path.exists(self.output_file_path):
            folder = os.path.dirname(self.output_file_path)
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                os.system(f'open "{folder}"')
            else:
                os.system(f'xdg-open "{folder}"')
        else:
            messagebox.showwarning("No Output", "No output file has been generated yet.")
    
    def log_status(self, message):
        """Append message to status text area"""
        self.status_text.config(state="normal")
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.config(state="disabled")
        self.root.update_idletasks()
    
    def clear_status(self):
        """Clear status text area"""
        self.status_text.config(state="normal")
        self.status_text.delete(1.0, tk.END)
        self.status_text.config(state="disabled")
    
    def run_optimization(self):
        """Run the optimization in a separate thread"""
        if self.is_running:
            messagebox.showwarning("Already Running", "Optimization is already in progress.")
            return
        
        if not self.input_file_path.get():
            messagebox.showerror("Error", "Please select an input Excel file.")
            return
        
        if not os.path.exists(self.input_file_path.get()):
            messagebox.showerror("Error", "Selected file does not exist.")
            return
        
        # Disable controls
        self.is_running = True
        self.run_button.config(state="disabled")
        self.open_folder_button.config(state="disabled")
        self.output_file_path = None
        self.clear_status()
        self.progress.start()
        
        # Run in separate thread to keep UI responsive
        thread = threading.Thread(target=self._run_optimization_thread, daemon=True)
        thread.start()
    
    def _run_optimization_thread(self):
        """Run optimization in background thread"""
        try:
            project_type = self.project_type.get()
            input_file = self.input_file_path.get()
            sheet_name = self.sheet_name.get().strip() or None
            allowed_deviation = self.allowed_deviation.get()
            
            self.log_status(f"Starting optimization for: {project_type.upper()}")
            self.log_status(f"Input file: {os.path.basename(input_file)}")
            if sheet_name:
                self.log_status(f"Sheet name: {sheet_name}")
            else:
                self.log_status("Sheet name: Auto-detect")
            self.log_status(f"Allowed deviation: {allowed_deviation} m")
            self.log_status("-" * 50)
            
            # Temporarily modify the script's global variables
            if project_type == "mod":
                self.log_status("Running MOD optimization...")
                # Save original values
                original_file = MOD_cutting_plan.INPUT_FILE
                original_sheet = MOD_cutting_plan.SHEET_NAME
                original_deviation = MOD_cutting_plan.ALLOWED_DEVIATION_M
                
                try:
                    MOD_cutting_plan.INPUT_FILE = input_file
                    MOD_cutting_plan.SHEET_NAME = sheet_name
                    MOD_cutting_plan.ALLOWED_DEVIATION_M = allowed_deviation
                    
                    # Capture print output
                    import io
                    from contextlib import redirect_stdout
                    
                    f = io.StringIO()
                    with redirect_stdout(f):
                        MOD_cutting_plan.main()
                    output = f.getvalue()
                    self.log_status(output)
                    
                finally:
                    # Restore original values
                    MOD_cutting_plan.INPUT_FILE = original_file
                    MOD_cutting_plan.SHEET_NAME = original_sheet
                    MOD_cutting_plan.ALLOWED_DEVIATION_M = original_deviation
                    
            elif project_type == "4th_sector":
                self.log_status("Running 4th Sector optimization...")
                original_file = fourth_sector_cutting_plan.INPUT_FILE
                original_sheet = fourth_sector_cutting_plan.SHEET_NAME
                original_deviation = fourth_sector_cutting_plan.ALLOWED_DEVIATION_M
                
                try:
                    fourth_sector_cutting_plan.INPUT_FILE = input_file
                    fourth_sector_cutting_plan.SHEET_NAME = sheet_name
                    fourth_sector_cutting_plan.ALLOWED_DEVIATION_M = allowed_deviation
                    
                    import io
                    from contextlib import redirect_stdout
                    
                    f = io.StringIO()
                    with redirect_stdout(f):
                        fourth_sector_cutting_plan.main()
                    output = f.getvalue()
                    self.log_status(output)
                    
                finally:
                    fourth_sector_cutting_plan.INPUT_FILE = original_file
                    fourth_sector_cutting_plan.SHEET_NAME = original_sheet
                    fourth_sector_cutting_plan.ALLOWED_DEVIATION_M = original_deviation
                    
            elif project_type == "mimo":
                self.log_status("Running MIMO optimization...")
                original_file = mimo_cutting_plan.INPUT_FILE
                original_sheet = mimo_cutting_plan.SHEET_NAME
                original_deviation = mimo_cutting_plan.ALLOWED_DEVIATION_M
                
                try:
                    mimo_cutting_plan.INPUT_FILE = input_file
                    mimo_cutting_plan.SHEET_NAME = sheet_name
                    mimo_cutting_plan.ALLOWED_DEVIATION_M = allowed_deviation
                    
                    import io
                    from contextlib import redirect_stdout
                    
                    f = io.StringIO()
                    with redirect_stdout(f):
                        mimo_cutting_plan.main()
                    output = f.getvalue()
                    self.log_status(output)
                    
                finally:
                    mimo_cutting_plan.INPUT_FILE = original_file
                    mimo_cutting_plan.SHEET_NAME = original_sheet
                    mimo_cutting_plan.ALLOWED_DEVIATION_M = original_deviation
            
            self.log_status("-" * 50)
            self.log_status("Optimization completed successfully!")
            
            # Determine output file location
            input_dir = os.path.dirname(input_file)
            if project_type == "mod":
                output_file = os.path.join(input_dir, "MOD_Cable_Cutting_Plan.xlsx")
            elif project_type == "4th_sector":
                output_file = os.path.join(input_dir, "4th_Sector_Cutting_Plan.xlsx")
            elif project_type == "mimo":
                output_file = os.path.join(input_dir, "MIMO_Cutting_Plan.xlsx")
            
            if os.path.exists(output_file):
                self.output_file_path = output_file
                self.log_status(f"\nOutput file saved to:")
                self.log_status(output_file)
                self.open_folder_button.config(state="normal")
                messagebox.showinfo("Success", 
                                  f"Optimization completed!\n\nOutput file:\n{output_file}")
            else:
                self.log_status("\nWarning: Expected output file not found.")
                self.output_file_path = None
                
        except Exception as e:
            error_msg = f"Error occurred: {str(e)}\n\n{traceback.format_exc()}"
            self.log_status("-" * 50)
            self.log_status("ERROR:")
            self.log_status(error_msg)
            messagebox.showerror("Error", f"An error occurred:\n\n{str(e)}")
        finally:
            # Re-enable controls
            self.is_running = False
            self.progress.stop()
            self.run_button.config(state="normal")
            if self.output_file_path is None:
                self.open_folder_button.config(state="disabled")


def main():
    root = tk.Tk()
    app = CableCuttingGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

