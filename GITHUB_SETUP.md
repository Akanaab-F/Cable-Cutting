# GitHub Setup Instructions

Follow these steps to upload this project to GitHub.

## Step 1: Create a GitHub Repository

1. Go to [GitHub.com](https://github.com) and sign in
2. Click the "+" icon in the top right → "New repository"
3. Name your repository (e.g., "cable-cutting-optimizer")
4. Choose Public or Private
5. **DO NOT** initialize with README, .gitignore, or license (we already have these)
6. Click "Create repository"

## Step 2: Initialize Git (if not already done)

Open Command Prompt or PowerShell in the project folder and run:

```bash
# Initialize git repository
git init

# Add all files (respecting .gitignore)
git add .

# Create initial commit
git commit -m "Initial commit: Cable Cutting Optimization Tool"
```

## Step 3: Connect to GitHub

Replace `YOUR_USERNAME` and `YOUR_REPO_NAME` with your actual GitHub username and repository name:

```bash
# Add remote repository
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Rename branch to main (if needed)
git branch -M main

# Push to GitHub
git push -u origin main
```

## Step 4: Verify Upload

1. Go to your GitHub repository page
2. You should see all your files
3. The README.md should display on the main page

## What Gets Uploaded

✅ **Included:**
- All Python source files (.py)
- Configuration files (.spec, .bat)
- Documentation (.md files)
- requirements.txt
- .gitignore

❌ **Excluded (by .gitignore):**
- `dist/` folder (build artifacts)
- `build/` folder (build artifacts)
- `.venv/` folder (virtual environment)
- `__pycache__/` folders
- `*.exe` files (executables - too large)
- Temporary Excel files (`~$*.xlsx`)
- IDE files

## Optional: Add Executable to Releases

If you want to share the executable:

1. Build the executable: `build_exe.bat`
2. Go to your GitHub repository
3. Click "Releases" → "Create a new release"
4. Tag version (e.g., "v1.0.0")
5. Upload `dist\CableCuttingOptimizer.exe` as an asset
6. Add release notes
7. Publish release

## Future Updates

To update your repository:

```bash
# Stage changes
git add .

# Commit changes
git commit -m "Description of changes"

# Push to GitHub
git push
```

## Troubleshooting

**"Repository not found" error:**
- Check repository name and username
- Verify you have access to the repository

**"Authentication failed":**
- Use GitHub Personal Access Token instead of password
- Or use GitHub Desktop for easier authentication

**Large file errors:**
- Make sure .gitignore is working (check that .exe files aren't being added)
- If needed: `git rm --cached dist/CableCuttingOptimizer.exe`

