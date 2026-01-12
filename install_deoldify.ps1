# Automated DeOldify Installation Script for Windows
# This script downloads and sets up DeOldify automatically

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "DeOldify Automatic Installation" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$projectRoot = $PSScriptRoot
$deoldifyDir = Join-Path $projectRoot "DeOldify"
$deoldifyZip = Join-Path $projectRoot "DeOldify-master.zip"
$modelsDir = Join-Path $deoldifyDir "models"

# Check if already installed
if (Test-Path $deoldifyDir) {
    Write-Host "DeOldify directory already exists: $deoldifyDir" -ForegroundColor Yellow
    $response = Read-Host "Do you want to reinstall? (Y/N)"
    if ($response -ne "Y" -and $response -ne "y") {
        Write-Host "Installation cancelled." -ForegroundColor Red
        exit
    }
    Write-Host "Removing existing DeOldify directory..." -ForegroundColor Yellow
    Remove-Item $deoldifyDir -Recurse -Force
}

# Step 1: Download DeOldify repository as ZIP
Write-Host ""
Write-Host "Step 1: Downloading DeOldify repository..." -ForegroundColor Green
Write-Host "This may take a few minutes..." -ForegroundColor Yellow

$deoldifyUrl = "https://github.com/jantic/DeOldify/archive/refs/heads/master.zip"

try {
    $ProgressPreference = 'Continue'
    Invoke-WebRequest -Uri $deoldifyUrl -OutFile $deoldifyZip -UseBasicParsing
    Write-Host "Download complete!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to download DeOldify repository: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please download manually:" -ForegroundColor Yellow
    Write-Host "1. Go to: $deoldifyUrl" -ForegroundColor Cyan
    Write-Host "2. Save the file as: DeOldify-master.zip" -ForegroundColor Cyan
    Write-Host "3. Extract it and rename 'DeOldify-master' to 'DeOldify'" -ForegroundColor Cyan
    exit 1
}

# Step 2: Extract ZIP file
Write-Host ""
Write-Host "Step 2: Extracting DeOldify repository..." -ForegroundColor Green

try {
    Expand-Archive -Path $deoldifyZip -DestinationPath $projectRoot -Force
    $extractedDir = Join-Path $projectRoot "DeOldify-master"
    
    if (Test-Path $extractedDir) {
        # Rename to DeOldify
        Rename-Item -Path $extractedDir -NewName "DeOldify" -Force
        Write-Host "Extraction complete!" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Extraction failed - directory not found" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "ERROR: Failed to extract ZIP file: $_" -ForegroundColor Red
    Write-Host "Please extract manually and rename 'DeOldify-master' to 'DeOldify'" -ForegroundColor Yellow
    exit 1
}

# Step 3: Clean up ZIP file
if (Test-Path $deoldifyZip) {
    Remove-Item $deoldifyZip -Force
}

# Step 4: Verify DeOldify structure
Write-Host ""
Write-Host "Step 3: Verifying DeOldify structure..." -ForegroundColor Green

$deoldifySubdir = Join-Path $deoldifyDir "deoldify"
if (-not (Test-Path $deoldifySubdir)) {
    Write-Host "ERROR: DeOldify structure is invalid - 'deoldify' subdirectory not found" -ForegroundColor Red
    Write-Host "Please check the extraction was successful" -ForegroundColor Yellow
    exit 1
}
Write-Host "DeOldify structure verified!" -ForegroundColor Green

# Step 5: Create models directory
Write-Host ""
Write-Host "Step 4: Creating models directory..." -ForegroundColor Green
if (-not (Test-Path $modelsDir)) {
    New-Item -ItemType Directory -Path $modelsDir -Force | Out-Null
}
Write-Host "Models directory ready: $modelsDir" -ForegroundColor Green

# Step 6: Download model weights
Write-Host ""
Write-Host "Step 5: Downloading model weights..." -ForegroundColor Green
Write-Host "This will download ~3GB of model files. This may take 10-30 minutes depending on your internet speed." -ForegroundColor Yellow
Write-Host ""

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

$downloadModels = Read-Host "Download model weights now? (Y/N)"
if ($downloadModels -eq "Y" -or $downloadModels -eq "y") {
    foreach ($model in $models) {
        if (Test-Path $model.File) {
            Write-Host "$($model.Name) model already exists. Skipping..." -ForegroundColor Yellow
            continue
        }
        
        Write-Host ""
        Write-Host "Downloading $($model.Name) model (~1.5GB)..." -ForegroundColor Cyan
        Write-Host "URL: $($model.Url)" -ForegroundColor Gray
        
        try {
            $ProgressPreference = 'Continue'
            Invoke-WebRequest -Uri $model.Url -OutFile $model.File -UseBasicParsing
            
            if (Test-Path $model.File) {
                $fileSize = (Get-Item $model.File).Length / 1MB
                Write-Host "$($model.Name) downloaded successfully! ($([math]::Round($fileSize, 2)) MB)" -ForegroundColor Green
            } else {
                Write-Host "WARNING: Download may have failed - file not found" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "WARNING: Failed to download $($model.Name): $_" -ForegroundColor Yellow
            Write-Host "You can download it manually later from: $($model.Url)" -ForegroundColor Cyan
        }
    }
} else {
    Write-Host ""
    Write-Host "Model download skipped. You can download them later:" -ForegroundColor Yellow
    foreach ($model in $models) {
        Write-Host "  $($model.Name): $($model.Url)" -ForegroundColor Cyan
        Write-Host "  Save to: $($model.File)" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Install fastai (if not already installed):" -ForegroundColor White
Write-Host "   pip install fastai" -ForegroundColor Cyan
Write-Host ""
Write-Host "2. Restart your Django server" -ForegroundColor White
Write-Host ""
Write-Host "3. Try colorizing an image - DeOldify should now work!" -ForegroundColor White
Write-Host ""
Write-Host "Note: First run may take longer as models load into memory." -ForegroundColor Gray
Write-Host ""
