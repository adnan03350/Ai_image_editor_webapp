# Reset Admin Password

## Quick Reset

Run this command to reset the admin password:

```bash
python manage.py changepassword admin
```

It will prompt you to enter a new password twice.

## Create New Superuser (Alternative)

If you prefer to create a new admin user:

```bash
python manage.py createsuperuser
```

This will ask for:
- Username
- Email
- Password

Then you can use that to log in to admin panel.

## Access Admin Panel

After resetting or creating:
1. Go to: **http://localhost:8000/admin/**
2. Login with your username and password
