# QUICK FIX: Redirect URI Mismatch

## The Problem
Error: `Error 400: redirect_uri_mismatch`

## The Solution (2 Minutes)

### 1. Go to Google Cloud Console
**Direct Link:** https://console.cloud.google.com/apis/credentials

### 2. Click Your OAuth Client ID
Find the one starting with `225826677790-...` and **click on it**

### 3. Add This EXACT URI
In "Authorized redirect URIs" section:
1. Click **"ADD URI"**
2. Paste this **EXACTLY** (copy the whole line):
   ```
   http://localhost:8000/accounts/google/login/callback/
   ```
3. Click **"ADD URI"** again and also add:
   ```
   http://127.0.0.1:8000/accounts/google/login/callback/
   ```

### 4. Click SAVE
Scroll down and click the **"SAVE"** button

### 5. Wait 30 Seconds
Then try logging in again

---

## ⚠️ Critical: Must Match Exactly

- ✅ `http://localhost:8000/accounts/google/login/callback/`
- ❌ `https://localhost:8000/accounts/google/login/callback/` (wrong protocol)
- ❌ `http://localhost:8000/accounts/google/login/callback` (missing slash)
- ❌ `http://127.0.0.1:8000/accounts/google/login/callback/` (if you use localhost)

## Still Not Working?

1. Make sure you **clicked SAVE**
2. Wait **1 full minute** for Google to update
3. **Clear browser cache** or use incognito mode
4. Verify the URI is in the list (check for typos)
