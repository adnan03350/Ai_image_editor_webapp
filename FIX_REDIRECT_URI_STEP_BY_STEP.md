# Fix Redirect URI Mismatch - Step by Step

## Error: `Error 400: redirect_uri_mismatch`

This means the redirect URI in Google Cloud Console doesn't match what Django is sending.

**Django is sending:** `http://localhost:8000/accounts/google/login/callback/`

## Step-by-Step Fix

### Step 1: Open Google Cloud Console

1. Go to: **https://console.cloud.google.com/**
2. Make sure you're in the **correct project** (the one with your OAuth Client ID)

### Step 2: Navigate to Credentials

1. In the left sidebar, click **"APIs & Services"**
2. Click **"Credentials"** (or go directly: https://console.cloud.google.com/apis/credentials)

### Step 3: Find Your OAuth Client ID

1. Look for your OAuth 2.0 Client ID
2. It should start with: `225826677790-...`
3. **Click on the Client ID name** (not the edit icon, click the name itself)

### Step 4: Add Redirect URI

1. Scroll down to **"Authorized redirect URIs"** section
2. Click **"ADD URI"** button
3. In the text box that appears, **copy and paste EXACTLY this**:
   ```
   http://localhost:8000/accounts/google/login/callback/
   ```
4. **Important**: 
   - Must be `http://` (NOT `https://`)
   - Must be `localhost` (NOT `127.0.0.1`)
   - Must have trailing slash `/` at the end
   - No spaces before or after

### Step 5: Also Add 127.0.0.1 (Recommended)

1. Click **"ADD URI"** again
2. Add this one too (in case you access via 127.0.0.1):
   ```
   http://127.0.0.1:8000/accounts/google/login/callback/
   ```

### Step 6: Verify JavaScript Origins

1. Scroll up to **"Authorized JavaScript origins"** section
2. Make sure you have:
   - `http://localhost:8000` (no trailing slash)
   - `http://127.0.0.1:8000` (optional, but recommended)

### Step 7: SAVE

1. Scroll to the bottom of the page
2. Click **"SAVE"** button (blue button at the bottom)
3. Wait for the success message

### Step 8: Wait and Test

1. **Wait 10-30 seconds** for Google to update
2. **Clear your browser cache** (or use incognito/private mode)
3. Go to: http://localhost:8000/auth/login/
4. Click "Sign in with Google"
5. Should work now!

## Visual Guide

Your "Authorized redirect URIs" section should look like this:

```
Authorized redirect URIs
┌─────────────────────────────────────────────────────────────┐
│ http://localhost:8000/accounts/google/login/callback/        │
│ http://127.0.0.1:8000/accounts/google/login/callback/       │
└─────────────────────────────────────────────────────────────┘
```

## Common Mistakes to Avoid

❌ **Wrong**: `https://localhost:8000/accounts/google/login/callback/` (using https)
❌ **Wrong**: `http://localhost:8000/accounts/google/login/callback` (missing trailing slash)
❌ **Wrong**: `http://127.0.0.1:8000/accounts/google/login/callback/` (if you're using localhost)
❌ **Wrong**: `http://localhost:8000/accounts/google/login/callback/ ` (extra space at end)
❌ **Wrong**: Not clicking "SAVE" button
✅ **Correct**: `http://localhost:8000/accounts/google/login/callback/`

## If You Don't See "Authorized redirect URIs" Section

1. Make sure you clicked on the **OAuth 2.0 Client ID** (not API Key or Service Account)
2. The section should be visible when editing the Client ID
3. If you still don't see it, try refreshing the page

## Still Not Working?

1. **Double-check the URI** - Copy it from here and paste it exactly
2. **Make sure you clicked SAVE** - Changes don't apply until you save
3. **Wait longer** - Sometimes Google takes up to 1 minute to update
4. **Clear browser cache completely**
5. **Try incognito/private mode**
6. **Check Django server logs** - Look for any error messages

## Verify It's Added Correctly

After saving, you should see the URI in the list. It should look exactly like:
```
http://localhost:8000/accounts/google/login/callback/
```

If it looks different (different protocol, different domain, missing slash), delete it and add it again.
