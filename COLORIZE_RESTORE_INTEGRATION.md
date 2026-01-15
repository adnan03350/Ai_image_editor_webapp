# Colorization & Restoration Model Integration

## Overview

The `ColorizeAndRestoreService` has been updated to use the advanced models from the `Colorizartion_&_Restoration` directory.

## New Implementation

The service now uses a wrapper module (`ai_services/colorize_restore_wrapper.py`) that integrates:

1. **Scratch Removal**: EraseScratches model (from zeroscratches package)
2. **Colorization**: OpenCV DNN Caffe model (129 MB model)
3. **Enhancement**: CodeFormer for face restoration and enhancement

## Pipeline

The `full_restore_image()` function performs:
1. **Step 1**: Remove scratches using EraseScratches
2. **Step 2**: Colorize the scratch-removed image using OpenCV DNN
3. **Step 3**: Enhance faces and overall image using CodeFormer (preserves original size)

## Requirements

The integration requires:
- `Colorizartion_&_Restoration` directory in project root
- Model weights in `Colorizartion_&_Restoration/Colorizartion_&_Restoration/weights/`
- `zeroscratches` package (for scratch removal)
- CodeFormer models (auto-downloaded on first use)

## Model Files Needed

1. **Colorization models** (in `weights/caffe_v2/`):
   - `colorization_deploy_v2.prototxt`
   - `colorization_release_v2.caffemodel`
   - `pts_in_hull.npy`

2. **CodeFormer model** (auto-downloaded):
   - `codeformer.pth` (from GitHub releases)

3. **EraseScratches models** (auto-downloaded via huggingface_hub):
   - Downloaded from `leonelhs/zeroscratches` repository

## Installation

Add to `requirements.txt`:
```
huggingface-hub>=0.16.0
zeroscratches>=0.1.0
```

## Usage

The service automatically uses the new models when processing images. No changes needed in the API or frontend.

## Fallback Behavior

If models are not available, the service will:
- Log warnings for missing components
- Continue with available components
- Return original image if all components fail

## Status

✅ Wrapper module created
✅ Service updated to use new models
✅ Path integration configured
✅ Error handling implemented
