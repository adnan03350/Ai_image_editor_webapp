# Git Setup Script for GitHub Upload
# Run this script after installing Git

Write-Host "Setting up Git repository for GitHub..." -ForegroundColor Green

# Check if git is available
try {
    $gitVersion = git --version
    Write-Host "✓ Git found: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Git is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Git from https://git-scm.com/download/win" -ForegroundColor Yellow
    exit 1
}

# Initialize git repository if not already initialized
if (-not (Test-Path .git)) {
    Write-Host "Initializing Git repository..." -ForegroundColor Cyan
    git init
} else {
    Write-Host "✓ Git repository already initialized" -ForegroundColor Green
}

# Check if .gitignore exists
if (Test-Path .gitignore) {
    Write-Host "✓ .gitignore file found" -ForegroundColor Green
} else {
    Write-Host "⚠ .gitignore file not found" -ForegroundColor Yellow
}

# Add all files
Write-Host "Adding files to staging area..." -ForegroundColor Cyan
git add .

# Check status
Write-Host "`nCurrent Git status:" -ForegroundColor Cyan
git status

Write-Host "`n" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Create a new repository on GitHub (https://github.com/new)" -ForegroundColor White
Write-Host "2. Copy the repository URL (e.g., https://github.com/username/repo-name.git)" -ForegroundColor White
Write-Host "3. Run the following commands:" -ForegroundColor White
Write-Host "   git commit -m 'Initial commit'" -ForegroundColor Cyan
Write-Host "   git branch -M main" -ForegroundColor Cyan
Write-Host "   git remote add origin <YOUR_GITHUB_REPO_URL>" -ForegroundColor Cyan
Write-Host "   git push -u origin main" -ForegroundColor Cyan
