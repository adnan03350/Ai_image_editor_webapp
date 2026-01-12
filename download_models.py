#!/usr/bin/env python
"""
Script to download AI models for the AI Image Editor.
"""
import os
import sys
import requests
from pathlib import Path
import hashlib

# Model URLs and checksums
MODELS = {
    'RealESRGAN_x4plus.pth': {
        'url': 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth',
        'size': 67108864,  # Approximate size in bytes
    },
    'GFPGANv1.4.pth': {
        'url': 'https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth',
        'size': 348628992,  # Approximate size in bytes
    },
}

def download_file(url, destination, chunk_size=8192):
    """Download a file with progress indicator."""
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    
    with open(destination, 'wb') as f:
        downloaded = 0
        for chunk in response.iter_content(chunk_size=chunk_size):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    sys.stdout.write(f'\rDownloading: {percent:.1f}% ({downloaded}/{total_size} bytes)')
                    sys.stdout.flush()
    
    sys.stdout.write('\n')
    print(f'Downloaded: {destination}')

def main():
    """Main function to download all models."""
    base_dir = Path(__file__).parent
    models_dir = base_dir / 'ai_models'
    models_dir.mkdir(exist_ok=True)
    
    print('AI Model Download Script')
    print('=' * 50)
    
    for model_name, model_info in MODELS.items():
        model_path = models_dir / model_name
        
        if model_path.exists():
            print(f'{model_name} already exists. Skipping...')
            continue
        
        print(f'Downloading {model_name}...')
        try:
            download_file(model_info['url'], model_path)
            print(f'✓ Successfully downloaded {model_name}')
        except Exception as e:
            print(f'✗ Error downloading {model_name}: {e}')
            if model_path.exists():
                model_path.unlink()
    
    print('\nModel download complete!')
    print(f'Models are stored in: {models_dir}')
    
    # Note about rembg (U²-Net)
    print('\nNote: U²-Net model for background removal will be downloaded')
    print('automatically by rembg on first use.')

if __name__ == '__main__':
    main()
