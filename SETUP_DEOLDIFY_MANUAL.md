# Manual DeOldify Setup (Without Git)

If you don't have Git installed, you can set up DeOldify manually by downloading the repository as a ZIP file.

## Step 1: Download DeOldify Repository

1. **Download the repository as ZIP:**
   - Go to: https://github.com/jantic/DeOldify/archive/refs/heads/master.zip
   - Download the ZIP file
   - Extract it to your project root directory
   - Rename the extracted folder from `DeOldify-master` to `DeOldify`

   Your project structure should look like:
   ```
   image_project/
   ├── DeOldify/
   │   ├── deoldify/
   │   ├── models/
   │   └── ... (other files)
   ├── ai_services/
   ├── config/
   └── ...
   ```

## Step 2: Create Models Directory

Create the models directory inside DeOldify:

**Windows (PowerShell):**
```powershell
mkdir DeOldify\models
```

**Or manually:**
- Navigate to the `DeOldify` folder
- Create a new folder named `models`

## Step 3: Download Model Weights

Download these model files and save them to `DeOldify/models/`:

1. **ColorizeArtistic model** (~1.5GB):
   - URL: https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth
   - Save to: `DeOldify/models/ColorizeArtistic_gen.pth`

2. **ColorizeStable model** (~1.5GB):
   - URL: https://data.deepai.org/deoldify/ColorizeStable_gen.pth
   - Save to: `DeOldify/models/ColorizeStable_gen.pth`

You can:
- Download directly in your browser and move the files to the models folder
- Or use PowerShell to download:

**PowerShell download (ColorizeArtistic):**
```powershell
Invoke-WebRequest -Uri "https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth" -OutFile "DeOldify\models\ColorizeArtistic_gen.pth"
```

**PowerShell download (ColorizeStable):**
```powershell
Invoke-WebRequest -Uri "https://data.deepai.org/deoldify/ColorizeStable_gen.pth" -OutFile "DeOldify\models\ColorizeStable_gen.pth"
```

**Note:** These files are large (~1.5GB each), so downloads may take several minutes.

## Step 4: Install fastai

Make sure fastai is installed:

```bash
pip install fastai
```

## Step 5: Verify Setup

Your directory structure should look like:

```
image_project/
├── DeOldify/
│   ├── deoldify/
│   ├── models/
│   │   ├── ColorizeArtistic_gen.pth
│   │   └── ColorizeStable_gen.pth
│   └── ... (other files)
├── ai_services/
├── config/
└── ...
```

## Step 6: Restart Django Server

After setup, restart your Django server:

```bash
python manage.py runserver 127.0.0.1:8001
```

## Step 7: Test

Try colorizing an image. You should see in the server logs:
- "DeOldify ColorizeArtistic model loaded successfully" or
- "DeOldify ColorizeStable model loaded successfully"

If you see these messages, DeOldify is working correctly!

## Troubleshooting

**Error: "DeOldify is not installed"**
- Check that `DeOldify` folder exists in project root
- Check that `DeOldify/deoldify` folder exists
- Check that models are in `DeOldify/models/` directory
- Restart Django server after setup

**Error: "fastai not found"**
- Install fastai: `pip install fastai`

**Model download fails**
- Check internet connection
- Try downloading in browser and moving files manually
- Verify file sizes (~1.5GB each)
