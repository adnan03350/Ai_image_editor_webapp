# Missing Dependencies for Colorization & Restoration

## Issue
The new Colorization & Restoration models require additional dependencies that are not currently installed.

## Missing Dependency
- `lpips` - Required by CodeFormer/basicsr for perceptual loss calculations

## Solution

Install the missing dependency:

```bash
pip install lpips
```

Or install all dependencies from the Colorization & Restoration requirements:

```bash
pip install -r "Colorizartion_&_Restoration/Colorizartion_&_Restoration/requirements.txt"
```

## Additional Dependencies (if needed)

The Colorization & Restoration module may also need:
- `lpips>=0.1.4` - For perceptual loss
- Other dependencies from `Colorizartion_&_Restoration/Colorizartion_&_Restoration/requirements.txt`

## After Installation

1. Restart your Django server
2. Test the Colorize & Restore feature
3. Check logs for any remaining missing dependencies

## Verification

To verify the module loads correctly:

```python
python -c "from ai_services.colorize_restore_wrapper import full_restore_image; print('Module loaded successfully')"
```

If you see errors, install the missing packages mentioned in the error message.
