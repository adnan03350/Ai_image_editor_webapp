# Correct JSON Format for Features Field

In Django Admin, when editing the **Features** field in SubscriptionPlan, you must use valid JSON format.

## ✅ Correct JSON Format:

```json
["100 images per month", "Super Resolution (4x upscaling)", "AI Colorization", "Photo Restoration", "Background Removal", "Face Enhancement", "Denoising & Sharpening", "Image Compression", "Format Conversion (PNG, JPEG, WEBP)", "No watermarks", "20MB max file size", "Standard processing speed", "All AI features included", "Email support"]
```

## Format Rules:

1. **Must start with `[` and end with `]`** (square brackets)
2. **Each feature must be in quotes** (double quotes `"`)
3. **Features separated by commas** (`,`)
4. **No trailing comma** after the last item

## Quick Copy-Paste for Basic Plan:

Copy this entire line and paste it in the Features field:

```json
["100 images per month", "Super Resolution (4x upscaling)", "AI Colorization", "Photo Restoration", "Background Removal", "Face Enhancement", "Denoising & Sharpening", "Image Compression", "Format Conversion (PNG, JPEG, WEBP)", "No watermarks", "20MB max file size", "Standard processing speed", "All AI features included", "Email support"]
```

## For Pro Plan:

```json
["Unlimited images", "All AI features", "No watermarks", "50MB max file size", "Priority processing", "API access", "Email support"]
```

## For Enterprise Plan:

```json
["Unlimited images", "All AI features", "No watermarks", "100MB max file size", "Priority processing", "API access", "Priority support", "Custom integrations"]
```

## Common Mistakes:

❌ **Wrong**: `100 images per month, Super Resolution` (missing quotes and brackets)
❌ **Wrong**: `["100 images per month", "Super Resolution"]` (trailing comma)
❌ **Wrong**: `'100 images per month', 'Super Resolution'` (single quotes - must use double)
✅ **Correct**: `["100 images per month", "Super Resolution"]`

## How to Edit in Django Admin:

1. Go to: http://localhost:8000/admin/payments/subscriptionplan/
2. Click on the plan you want to edit
3. Find the **Features** field
4. Paste the JSON format above
5. Click **Save**
