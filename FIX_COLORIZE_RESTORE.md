# Fix: "full_restore_image function not found" Error

## Problem
The error "full_restore_image function not found" occurs because the restoration module fails to load completely due to missing dependencies.

## Root Cause
When the module tries to import dependencies (like `lpips`), if they're missing, the module execution stops before the functions are defined. This means `full_restore_image` never gets added to the module namespace.

## Solution

### Step 1: Install Missing Dependencies

Install the required package:

```bash
pip install lpips
```

### Step 2: Install All Dependencies from Colorization & Restoration

You may also need other dependencies. Install from the requirements file:

```bash
pip install -r "Colorizartion_&_Restoration/Colorizartion_&_Restoration/requirements.txt"
```

Or install from your main requirements:

```bash
pip install -r requirements.txt
```

### Step 3: Verify Installation

Test if the module can now load:

```python
python -c "from ai_services.colorize_restore_wrapper import full_restore_image; print('Success!')"
```

### Step 4: Restart Django Server

After installing dependencies, restart your Django server:

```bash
python manage.py runserver
```

## Common Missing Dependencies

- `lpips` - Required by CodeFormer/basicsr
- `zeroscratches` - For scratch removal
- `huggingface-hub` - For model downloads
- Other basicsr dependencies

## Error Messages

If you see:
- "full_restore_image function not found" → Module failed to load (missing dependencies)
- "No module named 'lpips'" → Install lpips
- "Import error" → Check which specific module is missing

## After Fix

Once dependencies are installed, you should see in the logs:
```
Loading restoration module from: ...
Restoration module loaded successfully
Calling full_restore_image from Colorization & Restoration module
```
