# Fix Redirect URI Mismatch Error

## Error: `redirect_uri_mismatch`

This means the redirect URI in Google Cloud Console doesn't match what Django is sending.

## Quick Fix

### Step 1: Go to Google Cloud Console

1. Visit: https://console.cloud.google.com/
2. Select your project
3. Go to **"APIs & Services"** > **"Credentials"**
4. Find your OAuth 2.0 Client ID (the one starting with `225826677790-...`)
5. **Click on it to edit**

### Step 2: Add/Update Redirect URI

In the **"Authorized redirect URIs"** section:

1. **Add this EXACT URI** (copy and paste):
   ```
   http://localhost:8000/accounts/google/login/callback/
   ```

2. **Important Notes**:
   - Must be `http://` (not `https://`) for localhost
   - Must be `localhost` (not `127.0.0.1`)
   - Must include the trailing slash `/`
   - Must match exactly: `/accounts/google/login/callback/`

3. **Also add** (if you're using 127.0.0.1):
   ```
   http://127.0.0.1:8000/accounts/google/login/callback/
   ```

4. Click **"Save"**

### Step 3: Verify Authorized JavaScript Origins

In the same edit page, under **"Authorized JavaScript origins"**, make sure you have:
- `http://localhost:8000`
- `http://127.0.0.1:8000` (optional, if you use this)

### Step 4: Test Again

1. Wait a few seconds for Google to update
2. Go to: http://localhost:8000/auth/login/
3. Click "Sign in with Google"
4. Should work now!

## Common Mistakes

❌ **Wrong**: `http://127.0.0.1:8000/accounts/google/login/callback/` (if you're using localhost)
❌ **Wrong**: `http://localhost:8000/accounts/google/login/callback` (missing trailing slash)
❌ **Wrong**: `https://localhost:8000/accounts/google/login/callback/` (using https)
✅ **Correct**: `http://localhost:8000/accounts/google/login/callback/`

## If Still Not Working

1. **Clear browser cache** and try again
2. **Check the exact error** - Google will show what URI it received
3. **Verify in Django** - Make sure site domain is `localhost:8000`
   ```bash
   python manage.py setup_site
   ```
4. **Check if using 127.0.0.1** - If you access via `http://127.0.0.1:8000`, add that URI too

## Production Setup

When deploying to production, add your production domain:
```
https://your-domain.com/accounts/google/login/callback/
```
