# Quick Setup Guide for GAN-Based Models

## Colorization (DeOldify)

DeOldify is required for realistic GAN-based colorization. It requires manual setup because it's not available as a pip package.

### Easy Setup (Automated)

Run the setup script:

```bash
python setup_deoldify.py
```

This script will:
1. Clone the DeOldify repository
2. Download model weights automatically
3. Set up the directory structure

### Manual Setup

If the script doesn't work, follow these steps:

1. **Clone DeOldify repository:**
   ```bash
   git clone https://github.com/jantic/DeOldify.git
   ```

2. **Create models directory:**
   ```bash
   mkdir DeOldify/models
   ```

3. **Download model weights:**
   
   Option A: Use the setup script (downloads automatically)
   
   Option B: Download manually:
   - Artistic model: https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth
   - Stable model: https://data.deepai.org/deoldify/ColorizeStable_gen.pth
   
   Save them to `DeOldify/models/`

4. **Install fastai (if not already installed):**
   ```bash
   pip install fastai
   ```

5. **Restart your Django server**

### Verify Installation

After setup, restart the server and try colorizing an image. If DeOldify is properly installed, you should see:
- Log message: "DeOldify ColorizeArtistic model loaded successfully" or "DeOldify ColorizeStable model loaded successfully"
- Realistic colorization results (natural skin tones, realistic colors)

If you see "DeOldify is not installed" error, check:
- DeOldify directory exists in project root
- Models are in DeOldify/models/ directory
- fastai is installed: `pip install fastai`

## Old Photo Restoration

Restoration uses GFPGAN (automatically downloads) and optionally LaMa for better inpainting.

### GFPGAN (Required - Auto-downloads)

GFPGAN model weights download automatically on first use. No setup needed.

### LaMa (Optional - for better scratch removal)

For GAN-based inpainting (better scratch removal):

```bash
pip install lama-cleaner
```

If LaMa is not installed, the system uses improved OpenCV inpainting (which is still effective but not GAN-based).

## Troubleshooting

### Colorization Issues

**Error: "DeOldify is not installed"**
- Run `python setup_deoldify.py`
- Or manually clone DeOldify repository
- Ensure models are downloaded

**Poor colorization results (rainbow colors, unrealistic)**
- This means DeOldify is not being used (fallback algorithm removed)
- Check server logs for DeOldify loading messages
- Verify DeOldify is properly installed

### Restoration Issues

**Distorted/abstract output**
- Check server logs for errors
- GFPGAN model may not be downloaded correctly
- Try re-downloading GFPGAN model (delete `ai_models/GFPGANv1.4.pth` and restart)

**Poor scratch removal**
- Install LaMa for better results: `pip install lama-cleaner`
- Or the improved OpenCV inpainting should still work

## System Requirements

- Python 3.8+
- PyTorch (installed with requirements.txt)
- GPU recommended but not required (CPU works but slower)
- ~3-4GB disk space for models
- Git (for cloning DeOldify)
