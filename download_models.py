#!/usr/bin/env python
"""
Script to download AI models for the AI Image Editor.

Models downloaded:
  - RealESRGAN_x4plus.pth   (~64 MB)  – Super-resolution / upscaling
  - GFPGANv1.4.pth          (~332 MB) – Face enhancement
  - U²-Net (via rembg)       – Background removal (auto-downloaded on first use)
"""
import os
import sys
import requests
from pathlib import Path

# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------
MODELS = {
    'RealESRGAN_x4plus.pth': {
        'url': 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth',
        'description': 'Real-ESRGAN 4x upscaler (RRDBNet)',
        'min_size': 60_000_000,  # sanity-check: file should be > 60 MB
    },
    'GFPGANv1.4.pth': {
        'url': 'https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth',
        'description': 'GFPGAN face enhancement',
        'min_size': 300_000_000,  # > 300 MB
    },
}


def download_file(url, destination, chunk_size=8192):
    """Download a file with progress indicator."""
    response = requests.get(url, stream=True, timeout=300)
    response.raise_for_status()
    total_size = int(response.headers.get('content-length', 0))

    with open(destination, 'wb') as f:
        downloaded = 0
        for chunk in response.iter_content(chunk_size=chunk_size):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    mb_done = downloaded / (1024 * 1024)
                    mb_total = total_size / (1024 * 1024)
                    sys.stdout.write(
                        f'\r  Downloading: {percent:.1f}%  '
                        f'({mb_done:.1f} / {mb_total:.1f} MB)'
                    )
                    sys.stdout.flush()

    sys.stdout.write('\n')
    print(f'  Saved: {destination}')


def verify_model(path, min_size):
    """Return True if the model file exists and passes a basic size check."""
    if not path.exists():
        return False
    if path.stat().st_size < min_size:
        print(f'  WARNING: {path.name} is too small ({path.stat().st_size} bytes) – re-downloading …')
        path.unlink()
        return False
    return True


def main():
    """Main function to download all models."""
    base_dir = Path(__file__).parent
    models_dir = base_dir / 'ai_models'
    models_dir.mkdir(exist_ok=True)

    print('AI Model Download Script')
    print('=' * 60)

    for model_name, info in MODELS.items():
        model_path = models_dir / model_name
        print(f'\n[{info["description"]}]  {model_name}')

        if verify_model(model_path, info['min_size']):
            print(f'  Already exists ({model_path.stat().st_size / 1e6:.1f} MB). Skipping.')
            continue

        try:
            download_file(info['url'], model_path)
            if verify_model(model_path, info['min_size']):
                print(f'  ✓ Downloaded successfully.')
            else:
                print(f'  ✗ Downloaded file failed verification!')
        except Exception as e:
            print(f'  ✗ Error downloading {model_name}: {e}')
            if model_path.exists():
                model_path.unlink()

    print('\n' + '=' * 60)
    print('Model download complete!')
    print(f'Models directory: {models_dir}')
    print('\nNote: U²-Net model for background removal is auto-downloaded')
    print('by rembg on first use (no manual download needed).')
    print('=' * 60)


if __name__ == '__main__':
    main()
