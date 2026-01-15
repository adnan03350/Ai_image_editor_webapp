# Fix Google OAuth Error - Step by Step

## The Problem
Error: `DoesNotExist at /accounts/google/login/`

This means **no Google Social Application is configured** in Django.

## Solution: Add Google OAuth in Django Admin

### Step 1: Open Django Admin
Go to: **http://localhost:8000/admin/socialaccount/socialapp/**

(If you're not logged in, go to http://localhost:8000/admin/ and login first)

### Step 2: Click "Add social application"

### Step 3: Fill in the Form

You need your **Google OAuth Client ID** and **Client Secret**. 

**If you don't have them yet, see "Create Google OAuth Credentials" below.**

Fill in:
- **Provider**: Select "Google" from the dropdown
- **Name**: `Google`
- **Client id**: `your-client-id.apps.googleusercontent.com`
- **Secret key**: `your-client-secret`
- **Sites**: 
  - In the left box "Available sites", you should see "localhost:8000"
  - Click on it, then click the **→** arrow to move it to "Chosen sites" on the right

### Step 4: Click "Save"

### Step 5: Test
Go to http://localhost:8000/auth/login/ and click "Sign in with Google"

---

## Create Google OAuth Credentials (If You Don't Have Them)

### 1. Go to Google Cloud Console
Visit: https://console.cloud.google.com/

### 2. Create or Select Project
- Click project dropdown at top
- Click "New Project" or select existing
- Name: "AI Image Editor"

### 3. Configure OAuth Consent Screen
1. Go to "APIs & Services" > "OAuth consent screen"
2. User Type: **External** (unless you have Google Workspace)
3. Click "Create"
4. Fill in:
   - App name: `AI Image Editor`
   - User support email: Your email
   - Developer contact: Your email
5. Click "Save and Continue"
6. Scopes: Click "Add or Remove Scopes"
   - Select: `email`, `profile`
   - Click "Update"
7. Click "Save and Continue"
8. Test users: Add your email (`itxadhii0335@gmail.com`)
9. Click "Save and Continue"
10. Review and go back to dashboard

### 4. Create OAuth Client ID
1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Application type: **Web application**
4. Name: `AI Image Editor Web Client`
5. **Authorized JavaScript origins**:
   - Add: `http://localhost:8000`
6. **Authorized redirect URIs**:
   - Add: `http://localhost:8000/accounts/google/login/callback/`
   - ⚠️ **IMPORTANT**: Must match exactly, including trailing slash!
7. Click "Create"
8. **Copy the Client ID and Client Secret** (you'll only see the secret once!)

### 5. Add to Django Admin
Now go back to Step 1 above and add these credentials to Django.

---

## Quick Command Method (Alternative)

If you prefer using command line:

1. Add to `.env` file:
   ```env
   GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
   ```

2. Run:
   ```bash
   python manage.py setup_google_oauth
   ```

---

## Verify It's Working

After adding the Social Application:

1. Go to http://localhost:8000/auth/login/
2. Click "Sign in with Google"
3. You should be redirected to Google's sign-in page (not see an error)

If you still see an error, check:
- ✅ Social Application is saved in admin
- ✅ Site is linked (in "Chosen sites")
- ✅ Client ID and Secret are correct
- ✅ Redirect URI in Google Console matches exactly
- ✅ Server restarted after adding credentials
