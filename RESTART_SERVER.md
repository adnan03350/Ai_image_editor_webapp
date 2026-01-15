# How to Restart Django Server

## To Restart Your Django Server:

### Step 1: Stop the Current Server
- If the server is running in a terminal, press **Ctrl + C** to stop it
- Wait for it to fully stop

### Step 2: Start the Server Again
Run this command:
```bash
python manage.py runserver
```

Or if you want to specify a port:
```bash
python manage.py runserver 8000
```

### Step 3: Verify Stripe Keys Are Loaded
After restarting, you can verify the keys are loaded by checking the server output or running:
```bash
python diagnose_subscribe.py
```

## Important Notes:

1. **After adding/updating `.env` file, you MUST restart the server** for changes to take effect
2. **Stripe keys won't work** until the server is restarted
3. **Make sure the server starts without errors** - check the terminal output

## If Server Won't Start:

- Check for errors in the terminal
- Make sure no other process is using port 8000
- Verify `.env` file exists and is in the project root
- Check that all dependencies are installed
