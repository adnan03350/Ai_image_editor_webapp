# Google OAuth Quick Fix Guide

## Error: "Missing required parameter: client_id"

This error means Google OAuth credentials are not configured. Here's how to fix it:

## Quick Fix (Choose One Method)

### Method 1: Using Management Command (Easiest)

1. **Get your Google OAuth credentials**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Navigate to "APIs & Services" > "Credentials"
   - Find your OAuth 2.0 Client ID
   - Copy the **Client ID** and **Client Secret**

2. **Add to `.env` file**:
   ```env
   GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
   ```

3. **Run setup command**:
   ```bash
   python manage.py setup_google_oauth
   ```

   That's it! The command will automatically configure everything.

### Method 2: Using Django Admin

1. **Get your Google OAuth credentials** (same as Method 1, step 1)

2. **Go to Django Admin**:
   - Visit: `http://localhost:8000/admin/socialaccount/socialapp/`
   - Click "Add social application"

3. **Fill in the form**:
   - **Provider**: Select "Google" from dropdown
   - **Name**: "Google"
   - **Client id**: Paste your Client ID
   - **Secret key**: Paste your Client Secret
   - **Sites**: 
     - In "Available sites", select "localhost:8000" (or your site)
     - Click the right arrow (→) to move it to "Chosen sites"

4. **Click "Save"**

5. **Verify**:
   - The social application should appear in the list
   - Make sure your site is in the "Chosen sites" column

## Verify Setup

After setup, test it:

1. Go to `/auth/login/`
2. Click "Sign in with Google"
3. You should be redirected to Google's sign-in page (not see an error)

## Common Issues

### "Error 400: redirect_uri_mismatch"

Make sure in Google Cloud Console, your redirect URI is exactly:
- Development: `http://localhost:8000/accounts/google/login/callback/`
- Production: `https://your-domain.com/accounts/google/login/callback/`

### Still Getting "Missing client_id"

1. Check that you saved the Social Application in admin
2. Verify the Client ID is correct (no extra spaces)
3. Make sure your site is linked to the Social Application
4. Restart your Django server: `python manage.py runserver`

### "Access blocked: This app's request is invalid"

1. Check OAuth consent screen is configured in Google Console
2. Make sure you're using test mode (or have added test users)
3. Verify the Client ID matches what's in Google Console

## Need to Create Google OAuth Credentials?

If you don't have credentials yet, follow these steps:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Go to "APIs & Services" > "Credentials"
4. Click "Create Credentials" > "OAuth client ID"
5. Configure OAuth consent screen first (if prompted)
6. Application type: **Web application**
7. Authorized redirect URIs: `http://localhost:8000/accounts/google/login/callback/`
8. Copy the Client ID and Secret
9. Use Method 1 or 2 above to add them to Django

## Still Having Issues?

1. Check Django logs for detailed error messages
2. Verify your `.env` file has the credentials (if using Method 1)
3. Check that migrations ran: `python manage.py migrate`
4. Verify site is set up: `python manage.py setup_site`
