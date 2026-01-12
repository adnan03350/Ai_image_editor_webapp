# Google OAuth Setup Guide

This guide will help you set up Google OAuth authentication for your AI Image Editor application.

## Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click on the project dropdown at the top
3. Click "New Project"
4. Enter project name: "AI Image Editor" (or your preferred name)
5. Click "Create"

## Step 2: Enable Google+ API

1. In Google Cloud Console, go to "APIs & Services" > "Library"
2. Search for "Google+ API" or "Google Identity Services"
3. Click on it and click "Enable"

**Note**: Google+ API is deprecated, but we'll use Google Identity Services instead. The OAuth 2.0 credentials work with both.

## Step 3: Create OAuth 2.0 Credentials

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. If prompted, configure the OAuth consent screen first:
   - User Type: External (unless you have Google Workspace)
   - App name: "AI Image Editor"
   - User support email: Your email
   - Developer contact: Your email
   - Click "Save and Continue"
   - Scopes: Add `email` and `profile`
   - Click "Save and Continue"
   - Test users: Add your email (for testing)
   - Click "Save and Continue"
   - Review and go back to dashboard

4. Create OAuth Client ID:
   - Application type: **Web application**
   - Name: "AI Image Editor Web Client"
   - Authorized JavaScript origins:
     - `http://localhost:8000` (for development)
     - `https://your-domain.com` (for production)
   - Authorized redirect URIs:
     - `http://localhost:8000/accounts/google/login/callback/` (for development)
     - `https://your-domain.com/accounts/google/login/callback/` (for production)
   - Click "Create"
   - **Copy the Client ID and Client Secret**

## Step 4: Configure Environment Variables

Add these to your `.env` file:

```env
# Google OAuth Configuration
GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
```

## Step 5: Install Dependencies

```bash
pip install django-allauth
```

## Step 6: Run Migrations

```bash
python manage.py migrate
```

This will create the necessary tables for django-allauth.

## Step 7: Create Site in Django Admin

1. Go to `/admin/sites/site/`
2. Click on the default site (usually `example.com`)
3. Update:
   - **Domain name**: `localhost:8000` (for development) or `your-domain.com` (for production)
   - **Display name**: "AI Image Editor"
4. Click "Save"

## Step 8: Add Social Application

### Option A: Using Management Command (Recommended)

1. Set environment variables in your `.env` file:
   ```env
   GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
   ```

2. Run the setup command:
   ```bash
   python manage.py setup_google_oauth
   ```

   Or provide credentials directly:
   ```bash
   python manage.py setup_google_oauth --client-id "your-client-id" --client-secret "your-secret"
   ```

### Option B: Using Django Admin

1. Go to `/admin/socialaccount/socialapp/`
2. Click "Add social application"
3. Fill in:
   - **Provider**: Google
   - **Name**: "Google"
   - **Client id**: Your Google OAuth Client ID
   - **Secret key**: Your Google OAuth Client Secret
   - **Sites**: Select your site (move from "Available sites" to "Chosen sites")
4. Click "Save"

## Step 9: Test Google Sign-In

1. Start your development server:
   ```bash
   python manage.py runserver
   ```

2. Go to `/auth/login/` or `/auth/register/`
3. Click "Sign in with Google" or "Sign up with Google"
4. You should be redirected to Google's sign-in page
5. After signing in, you'll be redirected back and logged in

## Production Setup

### 1. Update OAuth Consent Screen

1. Go to "APIs & Services" > "OAuth consent screen"
2. Change from "Testing" to "Production"
3. Complete all required fields
4. Submit for verification (if needed for public apps)

### 2. Update Authorized URIs

1. Go to "APIs & Services" > "Credentials"
2. Edit your OAuth 2.0 Client ID
3. Update Authorized JavaScript origins:
   - `https://your-domain.com`
4. Update Authorized redirect URIs:
   - `https://your-domain.com/accounts/google/login/callback/`
5. Save

### 3. Update Site in Django Admin

1. Go to `/admin/sites/site/`
2. Update domain name to your production domain
3. Save

## Troubleshooting

### "Error 400: redirect_uri_mismatch"

- Check that your redirect URI in Google Console matches exactly:
  - Development: `http://localhost:8000/accounts/google/login/callback/`
  - Production: `https://your-domain.com/accounts/google/login/callback/`
- Make sure there's no trailing slash mismatch

### "Access blocked: This app's request is invalid"

- Check OAuth consent screen is configured
- Make sure you're using the correct Client ID
- Verify the app is not in restricted mode

### User not created after Google sign-in

- Check Django logs for errors
- Verify migrations ran successfully
- Check that email is being received from Google
- Ensure `SOCIALACCOUNT_AUTO_SIGNUP = True` in settings

### Email already exists error

- The adapter will automatically connect Google account to existing user with same email
- If issues persist, check `users/adapters.py`

## Security Notes

- ✅ Never commit `.env` file with OAuth credentials
- ✅ Use environment variables in production
- ✅ Keep Client Secret secure
- ✅ Use HTTPS in production
- ✅ Regularly rotate credentials
- ✅ Monitor OAuth usage in Google Cloud Console

## Additional Providers

To add more social providers (Facebook, GitHub, etc.):

1. Install provider: Already included in django-allauth
2. Add to `INSTALLED_APPS`: `'allauth.socialaccount.providers.facebook'`
3. Configure in `SOCIALACCOUNT_PROVIDERS` in settings.py
4. Add credentials in Django admin
5. Update templates with provider buttons

## Support

- Django Allauth Docs: https://docs.allauth.org/
- Google OAuth Docs: https://developers.google.com/identity/protocols/oauth2
- Google Cloud Console: https://console.cloud.google.com/
