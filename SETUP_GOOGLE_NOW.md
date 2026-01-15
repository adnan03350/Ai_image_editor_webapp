# Quick Setup: Fix Google OAuth Error

## Current Error
```
DoesNotExist at /accounts/google/login/
No exception message supplied
```

This means Google OAuth is not configured in Django. You need to add your Google OAuth credentials.

## Solution: Add Google OAuth Credentials

### Step 1: Get Your Google OAuth Credentials

If you already have them, skip to Step 2. If not:

1. Go to https://console.cloud.google.com/
2. Select your project (or create a new one)
3. Go to "APIs & Services" > "Credentials"
4. Click "Create Credentials" > "OAuth client ID"
5. If prompted, configure OAuth consent screen:
   - User Type: External
   - App name: "AI Image Editor"
   - Your email for support
   - Scopes: email, profile
   - Add your email as test user
6. Create OAuth Client ID:
   - Application type: **Web application**
   - Name: "AI Image Editor"
   - Authorized redirect URIs: `http://localhost:8000/accounts/google/login/callback/`
   - Click "Create"
7. **Copy the Client ID and Client Secret**

### Step 2: Add Credentials to Django

**Option A: Using Management Command (Easiest)**

1. Add to your `.env` file:
   ```env
   GOOGLE_OAUTH_CLIENT_ID=your-client-id-here.apps.googleusercontent.com
   GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret-here
   ```

2. Run:
   ```bash
   python manage.py setup_google_oauth
   ```

**Option B: Using Django Admin**

1. Go to: http://localhost:8000/admin/socialaccount/socialapp/
2. Click "Add social application"
3. Fill in:
   - **Provider**: Google
   - **Name**: Google
   - **Client id**: Your Client ID
   - **Secret key**: Your Client Secret
   - **Sites**: Select "localhost:8000" and move to "Chosen sites"
4. Click "Save"

### Step 3: Test

1. Go to http://localhost:8000/auth/login/
2. Click "Sign in with Google"
3. Should redirect to Google sign-in (not show error)

## Still Having Issues?

Make sure:
- ✅ Site is configured: `python manage.py setup_site`
- ✅ Migrations ran: `python manage.py migrate`
- ✅ Server restarted after adding credentials
- ✅ Redirect URI in Google Console matches exactly: `http://localhost:8000/accounts/google/login/callback/`
