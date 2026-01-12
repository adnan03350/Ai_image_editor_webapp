# Manual DeOldify Setup Script for Windows
# This script helps set up DeOldify without requiring Git

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "DeOldify Manual Setup Script" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = $PSScriptRoot
$deoldifyDir = Join-Path $projectRoot "DeOldify"
$modelsDir = Join-Path $deoldifyDir "models"

# Check if DeOldify already exists
if (Test-Path $deoldifyDir) {
    Write-Host "DeOldify directory already exists: $deoldifyDir" -ForegroundColor Yellow
    $response = Read-Host "Do you want to continue with model download? (Y/N)"
    if ($response -ne "Y" -and $response -ne "y") {
        Write-Host "Setup cancelled." -ForegroundColor Red
        exit
    }
} else {
    Write-Host "ERROR: DeOldify directory not found!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please follow these steps:" -ForegroundColor Yellow
    Write-Host "1. Download DeOldify repository as ZIP:" -ForegroundColor Yellow
    Write-Host "   https://github.com/jantic/DeOldify/archive/refs/heads/master.zip" -ForegroundColor Cyan
    Write-Host "2. Extract the ZIP file to your project root" -ForegroundColor Yellow
    Write-Host "3. Rename 'DeOldify-master' to 'DeOldify'" -ForegroundColor Yellow
    Write-Host "4. Run this script again" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "See SETUP_DEOLDIFY_MANUAL.md for detailed instructions." -ForegroundColor Yellow
    exit 1
}

# Check if deoldify subdirectory exists
$deoldifySubdir = Join-Path $deoldifyDir "deoldify"
if (-not (Test-Path $deoldifySubdir)) {
    Write-Host "ERROR: DeOldify/deoldify directory not found!" -ForegroundColor Red
    Write-Host "Please ensure you extracted the DeOldify repository correctly." -ForegroundColor Yellow
    exit 1
}

# Create models directory
if (-not (Test-Path $modelsDir)) {
    Write-Host "Creating models directory..." -ForegroundColor Green
    New-Item -ItemType Directory -Path $modelsDir -Force | Out-Null
}

Write-Host "Models directory: $modelsDir" -ForegroundColor Green
Write-Host ""

# Download model weights
$models = @(
    @{
        Name = "ColorizeArtistic"
        Url = "https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth"
        File = Join-Path $modelsDir "ColorizeArtistic_gen.pth"
    },
    @{
        Name = "ColorizeStable"
        Url = "https://data.deepai.org/deoldify/ColorizeStable_gen.pth"
        File = Join-Path $modelsDir "ColorizeStable_gen.pth"
    }
)

foreach ($model in $models) {
    if (Test-Path $model.File) {
        Write-Host "$($model.Name) model already exists: $($model.File)" -ForegroundColor Yellow
        $response = Read-Host "Re-download $($model.Name)? (Y/N)"
        if ($response -ne "Y" -and $response -ne "y") {
            continue
        }
        Remove-Item $model.File -Force
    }
    
    Write-Host ""
    Write-Host "Downloading $($model.Name) model..." -ForegroundColor Cyan
    Write-Host "URL: $($model.Url)" -ForegroundColor Gray
    Write-Host "This may take several minutes (file is ~1.5GB)..." -ForegroundColor Yellow
    Write-Host ""
    
    try {
        # Use Invoke-WebRequest with progress
        $ProgressPreference = 'Continue'
        Invoke-WebRequest -Uri $model.Url -OutFile $model.File -UseBasicParsing
        
        if (Test-Path $model.File) {
            $fileSize = (Get-Item $model.File).Length / 1MB
            Write-Host "$($model.Name) downloaded successfully! ($([math]::Round($fileSize, 2)) MB)" -ForegroundColor Green
        } else {
            Write-Host "ERROR: Download failed - file not found!" -ForegroundColor Red
        }
    } catch {
        Write-Host "ERROR: Failed to download $($model.Name): $_" -ForegroundColor Red
        Write-Host ""
        Write-Host "You can download manually:" -ForegroundColor Yellow
        Write-Host "  URL: $($model.Url)" -ForegroundColor Cyan
        Write-Host "  Save to: $($model.File)" -ForegroundColor Cyan
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Make sure fastai is installed: pip install fastai" -ForegroundColor White
Write-Host "2. Restart your Django server" -ForegroundColor White
Write-Host "3. Try colorizing an image - DeOldify should now work!" -ForegroundColor White
Write-Host ""
Write-Host "Note: First run may take longer as models load into memory." -ForegroundColor Gray
Write-Host ""
