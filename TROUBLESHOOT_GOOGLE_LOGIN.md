# Troubleshoot Google Login Failure

## Error: "Third-Party Login Failure"

This error can have several causes. Let's fix them one by one.

## Step 1: Verify Redirect URI (Most Common)

1. Go to https://console.cloud.google.com/apis/credentials
2. Click your OAuth Client ID
3. Under "Authorized redirect URIs", make sure you have:
   ```
   http://localhost:8000/accounts/google/login/callback/
   ```
4. Also add (if you use 127.0.0.1):
   ```
   http://127.0.0.1:8000/accounts/google/login/callback/
   ```
5. Click "Save"

## Step 2: Check OAuth Consent Screen

1. Go to https://console.cloud.google.com/apis/credentials/consent
2. Make sure:
   - **Publishing status**: Testing (for development)
   - **User type**: External
   - **Test users**: Your email (`itxadhii0335@gmail.com`) is added
3. If your email is not in test users:
   - Click "Add Users"
   - Add: `itxadhii0335@gmail.com`
   - Click "Add"

## Step 3: Verify Scopes

1. In OAuth consent screen
2. Make sure these scopes are added:
   - `email`
   - `profile`
   - `openid`

## Step 4: Check Django Configuration

Verify the Social Application is configured correctly:

1. Go to: http://localhost:8000/admin/socialaccount/socialapp/
2. Click on your Google application
3. Verify:
   - Provider: Google
   - Client id: `225826677790-42kpdlhj3kcacd2baqon229nqsgvqjj0.apps.googleusercontent.com`
   - Sites: `localhost:8000` is in "Chosen sites"

## Step 5: Check Django Logs

Look at your Django server console for detailed error messages. Common errors:

- **"redirect_uri_mismatch"**: Redirect URI not added in Google Console
- **"access_denied"**: User not in test users list
- **"invalid_client"**: Client ID or Secret is wrong

## Step 6: Clear Browser Cache

1. Clear browser cache and cookies
2. Try in incognito/private mode
3. Try a different browser

## Step 7: Verify Site Configuration

Run:
```bash
python manage.py setup_site
```

Make sure domain is `localhost:8000`

## Common Issues & Solutions

### Issue 1: "Access blocked: This app's request is invalid"
**Solution**: 
- Add your email to test users in OAuth consent screen
- Make sure app is in "Testing" mode (not Production)

### Issue 2: "redirect_uri_mismatch"
**Solution**: 
- Add exact redirect URI: `http://localhost:8000/accounts/google/login/callback/`
- Check for typos, trailing slashes, http vs https

### Issue 3: "invalid_client"
**Solution**: 
- Verify Client ID and Secret in Django admin match Google Console
- Re-run: `python manage.py setup_google_oauth --client-id "..." --client-secret "..."`

### Issue 4: User created but not logged in
**Solution**: 
- Check `SOCIALACCOUNT_AUTO_SIGNUP = True` in settings (already set)
- Check adapter is working correctly

## Debug Mode

To see detailed errors, check your Django server console output when you try to login.

## Still Not Working?

1. Check Django server logs for the exact error
2. Verify all steps above
3. Try creating a fresh OAuth Client ID in Google Console
4. Make sure you're using the same Google account that's in test users
