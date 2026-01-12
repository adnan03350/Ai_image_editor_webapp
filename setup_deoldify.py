"""
Setup script for DeOldify colorization model.

This script automates the installation of DeOldify for realistic GAN-based colorization.
"""
import os
import sys
import subprocess
import requests
from pathlib import Path
from urllib.parse import urlparse

def run_command(cmd, check=True, shell=False):
    """Run a shell command."""
    print(f"Running: {cmd}")
    try:
        if shell:
            result = subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)
        else:
            result = subprocess.run(cmd, check=check, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        if e.stderr:
            print(f"Error output: {e.stderr}")
        return False
    except Exception as e:
        print(f"Exception: {e}")
        return False

def download_file(url, dest_path):
    """Download a file with progress."""
    print(f"Downloading {url} to {dest_path}...")
    try:
        response = requests.get(url, stream=True, timeout=300)
        response.raise_for_status()
        total_size = int(response.headers.get('content-length', 0))
        downloaded_size = 0
        
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded_size += len(chunk)
                if total_size:
                    progress = (downloaded_size / total_size) * 100
                    if int(progress) % 10 == 0:
                        print(f"  Progress: {downloaded_size / (1024*1024):.1f}MB / {total_size / (1024*1024):.1f}MB ({progress:.1f}%)")
        print(f"Downloaded: {dest_path}")
        return True
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return False

def setup_deoldify():
    """Set up DeOldify repository and models."""
    base_dir = Path(__file__).parent
    deoldify_dir = base_dir / 'DeOldify'
    
    print("=" * 60)
    print("DeOldify Setup Script")
    print("=" * 60)
    print()
    
    # Check if git is available
    if not run_command(['git', '--version'], check=False):
        print("ERROR: git is not installed. Please install git first.")
        print("Download from: https://git-scm.com/downloads")
        return False
    
    # Clone DeOldify repository
    if deoldify_dir.exists():
        print(f"DeOldify directory already exists: {deoldify_dir}")
        response = input("Do you want to re-clone? (y/N): ").strip().lower()
        if response == 'y':
            import shutil
            print(f"Removing existing directory...")
            shutil.rmtree(deoldify_dir)
        else:
            print("Using existing DeOldify directory.")
    else:
        print("Cloning DeOldify repository...")
        if not run_command(['git', 'clone', 'https://github.com/jantic/DeOldify.git', str(deoldify_dir)]):
            print("ERROR: Failed to clone DeOldify repository.")
            return False
        print("DeOldify repository cloned successfully.")
    
    # Create models directory
    models_dir = deoldify_dir / 'models'
    models_dir.mkdir(exist_ok=True)
    
    # Download model weights
    print()
    print("Downloading DeOldify model weights...")
    print("(This may take a while, models are large ~1-2GB each)")
    print()
    
    models = [
        {
            'name': 'ColorizeArtistic',
            'url': 'https://data.deepai.org/deoldify/ColorizeArtistic_gen.pth',
            'file': models_dir / 'ColorizeArtistic_gen.pth'
        },
        {
            'name': 'ColorizeStable',
            'url': 'https://data.deepai.org/deoldify/ColorizeStable_gen.pth',
            'file': models_dir / 'ColorizeStable_gen.pth'
        }
    ]
    
    for model in models:
        if model['file'].exists():
            print(f"{model['name']} model already exists: {model['file']}")
            response = input(f"Re-download {model['name']}? (y/N): ").strip().lower()
            if response != 'y':
                continue
        
        if not download_file(model['url'], model['file']):
            print(f"WARNING: Failed to download {model['name']} model.")
            print("You can download it manually from:")
            print(f"  {model['url']}")
            print(f"  Save to: {model['file']}")
    
    print()
    print("=" * 60)
    print("DeOldify Setup Complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Make sure fastai is installed: pip install fastai")
    print("2. Restart your Django server")
    print("3. Try colorizing an image - DeOldify should now work!")
    print()
    print("Note: First run may take longer as models load into memory.")
    print("GPU is recommended but not required (CPU works but slower).")
    print()
    
    return True

if __name__ == '__main__':
    try:
        success = setup_deoldify()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nSetup interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
