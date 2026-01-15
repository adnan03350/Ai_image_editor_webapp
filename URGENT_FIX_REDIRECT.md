# ⚠️ URGENT: Fix Redirect URI Mismatch

## You're Still Getting This Error
```
Error 400: redirect_uri_mismatch
```

## The Problem
The redirect URI in Google Cloud Console **does NOT match** what Django is sending.

## The Solution (Do This Now)

### Step 1: Open Google Cloud Console
**Click this link:** https://console.cloud.google.com/apis/credentials

### Step 2: Find Your OAuth Client ID
1. Look for: `225826677790-42kpdlhj3kcacd2baqon229nqsgvqjj0.apps.googleusercontent.com`
2. **CLICK ON THE NAME** (the blue text, not any icon)

### Step 3: Scroll to "Authorized redirect URIs"
You should see a section that says **"Authorized redirect URIs"**

### Step 4: Delete ALL Existing URIs (If Any)
1. If there are any URIs already listed, **DELETE THEM ALL**
2. Click the X or trash icon next to each one

### Step 5: Add the CORRECT URI
1. Click **"ADD URI"** button
2. A text box will appear
3. **Type or paste EXACTLY this** (character by character):
   ```
   http://localhost:8000/accounts/google/login/callback/
   ```
4. **VERIFY** it looks exactly like above:
   - Starts with `http://` (NOT https)
   - Has `localhost:8000` (NOT 127.0.0.1)
   - Has `/accounts/google/login/callback/` at the end
   - Has trailing slash `/` at the very end
   - NO spaces anywhere

### Step 6: Add Second URI (Optional but Recommended)
1. Click **"ADD URI"** again
2. Add:
   ```
   http://127.0.0.1:8000/accounts/google/login/callback/
   ```

### Step 7: Scroll Down and Click SAVE
1. Scroll all the way to the bottom
2. Find the blue **"SAVE"** button
3. **CLICK IT**
4. Wait for confirmation message

### Step 8: Wait 60 Seconds
Google needs time to update. Wait a full minute.

### Step 9: Clear Browser and Try Again
1. Close your browser completely
2. Open it again (or use incognito/private mode)
3. Go to: http://localhost:8000/auth/login/
4. Click "Sign in with Google"

---

## ⚠️ CRITICAL CHECKLIST

Before you say "it's still not working", verify:

- [ ] I clicked on the OAuth Client ID (not API Key)
- [ ] I deleted all old redirect URIs
- [ ] I added: `http://localhost:8000/accounts/google/login/callback/`
- [ ] I checked for typos (http not https, localhost not 127.0.0.1, has trailing slash)
- [ ] I clicked the SAVE button at the bottom
- [ ] I waited at least 60 seconds after saving
- [ ] I cleared my browser cache or used incognito mode
- [ ] I'm accessing the site via `http://localhost:8000` (not 127.0.0.1)

## What the URI Should Look Like

**CORRECT:**
```
http://localhost:8000/accounts/google/login/callback/
```

**WRONG Examples:**
- `https://localhost:8000/accounts/google/login/callback/` ❌ (https instead of http)
- `http://localhost:8000/accounts/google/login/callback` ❌ (missing trailing slash)
- `http://127.0.0.1:8000/accounts/google/login/callback/` ❌ (127.0.0.1 instead of localhost)
- `http://localhost:8000/accounts/google/login/callback/ ` ❌ (space at end)

## Still Not Working?

1. **Take a screenshot** of your "Authorized redirect URIs" section in Google Console
2. **Check your Django server terminal** - look for any error messages
3. **Verify you're using the correct OAuth Client ID** - the one starting with `225826677790-...`

## Need Help?

If you've done all of the above and it's still not working:
1. Check if you're accessing the site via `http://127.0.0.1:8000` instead of `http://localhost:8000`
2. If yes, make sure you added BOTH URIs (localhost AND 127.0.0.1)
3. Try creating a NEW OAuth Client ID in Google Console and use that instead
