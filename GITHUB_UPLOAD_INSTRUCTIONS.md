# Instructions for Uploading to GitHub

## Prerequisites

1. **Install Git for Windows**
   - Download from: https://git-scm.com/download/win
   - During installation, make sure to select "Add Git to PATH"
   - Restart your terminal/IDE after installation

2. **Create a GitHub Account** (if you don't have one)
   - Sign up at: https://github.com/signup

## Steps to Upload

### Step 1: Create a New Repository on GitHub

1. Go to https://github.com/new
2. Enter a repository name (e.g., `ai-image-editor` or `image-project`)
3. Choose Public or Private
4. **DO NOT** initialize with README, .gitignore, or license (we already have these)
5. Click "Create repository"

### Step 2: Initialize Git Locally

Open PowerShell in the project directory and run:

```powershell
# Navigate to project directory
cd C:\Users\Little_Wolf\Desktop\projects\image_project

# Initialize git (if not already done)
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: AI Image Editor project"

# Set main branch
git branch -M main
```

### Step 3: Connect to GitHub and Push

After creating the repository on GitHub, you'll see a page with setup instructions. Use these commands:

```powershell
# Add your GitHub repository as remote (replace with your actual repo URL)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Push to GitHub
git push -u origin main
```

**Note:** You'll be prompted for your GitHub username and password/token. For security, GitHub now requires a Personal Access Token instead of a password.

### Step 4: Create a Personal Access Token (if needed)

1. Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Give it a name and select scopes: `repo` (full control of private repositories)
4. Click "Generate token"
5. Copy the token and use it as your password when pushing

## Alternative: Using GitHub Desktop

If you prefer a GUI:

1. Download GitHub Desktop: https://desktop.github.com/
2. Install and sign in with your GitHub account
3. Click "File" → "Add Local Repository"
4. Browse to: `C:\Users\Little_Wolf\Desktop\projects\image_project`
5. Click "Publish repository" button
6. Choose a name and visibility, then click "Publish Repository"

## Quick Setup Script

You can also run the provided PowerShell script:

```powershell
cd C:\Users\Little_Wolf\Desktop\projects\image_project
.\setup_git.ps1
```

Then follow the instructions it provides.

## Important Notes

- The `.gitignore` file is already configured to exclude:
  - Python cache files (`__pycache__/`, `*.pyc`)
  - Database files (`db.sqlite3`)
  - Environment files (`.env`)
  - Virtual environments (`venv/`, `.venv/`)
  - AI model files (`ai_models/`, `*.pth`, `*.onnx`, `*.pt`)
  - Media and static files

- **Do NOT commit sensitive information:**
  - `.env` files with secrets
  - Database files
  - API keys or tokens

- Large files (AI models) are excluded by default. If you need to include them, consider using Git LFS (Large File Storage).
