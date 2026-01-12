# DeOldify Setup Instructions

For realistic, natural colorization of black-and-white images, DeOldify is required. This document explains how to set it up.

## What is DeOldify?

DeOldify is a free, open-source deep learning model for colorizing and restoring old images. It uses GANs (Generative Adversarial Networks) to produce realistic, natural colors.

## Setup Instructions

### Option 1: Automated Setup (Recommended)

Use the automated setup script:

```bash
python setup_deoldify.py
```

This script will:
- Clone the DeOldify repository automatically
- Download model weights (~2-3GB total)
- Set up the directory structure

**Requirements:**
- Git must be installed ([Download Git](https://git-scm.com/downloads))
- Internet connection for downloading models
- ~3-4GB free disk space

### Option 2: Manual Setup

If the automated script doesn't work, follow these steps:

1. **Clone DeOldify Repository**
   ```bash
   cd /path/to/your/project
   git clone https://github.com/jantic/DeOldify.git
   ```

2. **Create models directory**
   ```bash
   mkdir DeOldify/models
   ```

3. **Download Model Weights**
   
   Download these files and save them to `DeOldify/models/`:
   - Artistic model: https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth (~1.5GB)
   - Stable model: https://data.deepai.org/deoldify/ColorizeStable_gen.pth (~1.5GB)

4. **Install Dependencies**
   ```bash
   pip install fastai
   ```
   (Other dependencies should already be installed)

5. **Restart Django Server**
   After setup, restart your Django server for changes to take effect.

## Model Variants

- **ColorizeArtistic**: More vibrant colors, good for general images
- **ColorizeStable**: More consistent, natural colors, good for portraits

The service will try Artistic first, then fall back to Stable if needed.

## Notes

- DeOldify requires significant disk space for models (~2-3GB)
- First run will download models automatically
- GPU recommended but not required (CPU works but slower)
