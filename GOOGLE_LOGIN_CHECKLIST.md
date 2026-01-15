# Google Login Failure - Complete Checklist

## Error: "Third-Party Login Failure"

Follow this checklist to fix the issue:

## ✅ Checklist

### 1. Redirect URI in Google Console
- [ ] Go to: https://console.cloud.google.com/apis/credentials
- [ ] Click your OAuth Client ID
- [ ] Under "Authorized redirect URIs", verify you have:
  ```
  http://localhost:8000/accounts/google/login/callback/
  ```
- [ ] Also add (if using 127.0.0.1):
  ```
  http://127.0.0.1:8000/accounts/google/login/callback/
  ```
- [ ] Click "Save"

### 2. OAuth Consent Screen
- [ ] Go to: https://console.cloud.google.com/apis/credentials/consent
- [ ] Publishing status: **Testing** (for development)
- [ ] User type: **External**
- [ ] **Test users**: Your email `itxadhii0335@gmail.com` is added
  - If not, click "Add Users" and add it
- [ ] Scopes include: `email`, `profile`, `openid`

### 3. Authorized JavaScript Origins
- [ ] In OAuth Client ID settings
- [ ] Under "Authorized JavaScript origins", add:
  ```
  http://localhost:8000
  ```
- [ ] Also add (if using 127.0.0.1):
  ```
  http://127.0.0.1:8000
  ```

### 4. Django Social Application
- [ ] Go to: http://localhost:8000/admin/socialaccount/socialapp/
- [ ] Verify Google application exists
- [ ] Check:
  - Provider: Google
  - Client ID: `225826677790-42kpdlhj3kcacd2baqon229nqsgvqjj0.apps.googleusercontent.com`
  - Secret: Set (not empty)
  - Sites: `localhost:8000` is in "Chosen sites"

### 5. Django Site Configuration
- [ ] Run: `python manage.py setup_site`
- [ ] Verify domain is: `localhost:8000`

### 6. Browser & Cache
- [ ] Clear browser cache
- [ ] Try incognito/private mode
- [ ] Try different browser

### 7. Check Django Server Logs
- [ ] Look at your terminal where Django server is running
- [ ] Look for error messages when you try to login
- [ ] Common errors:
  - `redirect_uri_mismatch` → Fix redirect URI
  - `access_denied` → Add email to test users
  - `invalid_client` → Check Client ID/Secret

## Most Common Issues

### Issue 1: Redirect URI Mismatch
**Fix**: Add exact URI in Google Console:
```
http://localhost:8000/accounts/google/login/callback/
```

### Issue 2: Test User Not Added
**Fix**: 
1. Go to OAuth consent screen
2. Add `itxadhii0335@gmail.com` to test users
3. Save

### Issue 3: Wrong OAuth Consent Screen Mode
**Fix**: 
- For development: Must be in "Testing" mode
- Your email must be in test users list

## Quick Test

After fixing all items:

1. Clear browser cache
2. Go to: http://localhost:8000/auth/login/
3. Click "Sign in with Google"
4. Should redirect to Google sign-in page
5. After signing in, should redirect back and log you in

## Still Not Working?

Check Django server console for the exact error message. The error will tell you what's wrong:
- `redirect_uri_mismatch` → Redirect URI issue
- `access_denied` → Test user issue
- `invalid_client` → Client ID/Secret issue
