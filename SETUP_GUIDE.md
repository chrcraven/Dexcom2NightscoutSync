# Complete Setup Guide - Dexcom to Nightscout Sync

This guide walks you through setting up the sync service using the **official Dexcom Developer API**.

## Overview

The setup involves 4 main steps:
1. Register with Dexcom Developer Portal
2. Configure your environment
3. Get OAuth tokens
4. Start the sync service

**Time required:** ~15 minutes

---

## Step 1: Dexcom Developer Portal Setup

### 1.1 Create Developer Account

1. Visit https://developer.dexcom.com/
2. Click "Sign Up" or "Get Started"
3. Create an account (or log in with existing Dexcom account)
4. Verify your email

### 1.2 Create an Application

1. Log in to the Developer Portal
2. Navigate to "My Apps" or "Applications"
3. Click "Create New Application"
4. Fill in the details:
   - **Name:** Nightscout Sync (or your preferred name)
   - **Description:** Sync Dexcom data to Nightscout
   - **Redirect URI:** `http://localhost:8080/callback` ⚠️ **Must be exact**
   - **Scopes:** Select "offline_access" (for refresh tokens)

5. Submit the application
6. Wait for approval (usually instant for personal use)

### 1.3 Get Your Credentials

Once approved, you'll see:
- **Client ID** - Long alphanumeric string
- **Client Secret** - Another long string

**⚠️ Keep these secret! Don't share publicly.**

Copy both values - you'll need them in the next step.

---

## Step 2: Configure Environment

### 2.1 Download/Clone the Project

Download all the project files to a directory on your computer.

### 2.2 Create .env File

```bash
cd /path/to/project
cp .env.example .env
```

### 2.3 Edit .env File

Open `.env` in a text editor and fill in:

```env
# ============================================
# Dexcom Developer API Configuration
# ============================================
DEXCOM_CLIENT_ID=paste_your_client_id_here
DEXCOM_CLIENT_SECRET=paste_your_client_secret_here
DEXCOM_REDIRECT_URI=http://localhost:8080/callback
DEXCOM_REFRESH_TOKEN=    # Leave empty for now
DEXCOM_SANDBOX=false      # Use false for real data

# ============================================
# Nightscout Configuration
# ============================================
NIGHTSCOUT_URL=https://your-nightscout.herokuapp.com
NIGHTSCOUT_API_SECRET=your_api_secret

# ============================================
# Sync Settings (Optional - use defaults)
# ============================================
SYNC_INTERVAL_MINUTES=5
LOOKBACK_HOURS=24

# ============================================
# What to Sync (Optional - defaults to true)
# ============================================
SYNC_GLUCOSE=true
SYNC_INSULIN=true
SYNC_CARBS=true
SYNC_EXERCISE=true
SYNC_CALIBRATIONS=true
SYNC_HEALTH_EVENTS=true
SYNC_NOTES=true

# ============================================
# Special Options (Optional)
# ============================================
INSULIN_AS_NOTE=false
TRACK_TRANSMITTER_CHANGES=true
TRACK_SENSOR_CHANGES=true
```

**Save the file.**

---

## Step 3: OAuth Authorization

This step authorizes the application to access your Dexcom data.

### 3.1 Install Python Dependencies

```bash
pip install requests --break-system-packages
```

Or if you have pip without the flag:
```bash
pip install requests
```

### 3.2 Run OAuth Setup

```bash
python3 oauth_setup.py
```

**What happens:**
1. Script reads your Client ID/Secret from .env
2. Opens your web browser
3. You see Dexcom login page
4. Log in with your Dexcom account
5. Dexcom asks "Allow access?" - Click **Allow**
6. Browser redirects to localhost (you'll see success message)
7. Terminal displays your refresh token

### 3.3 Expected Output

```
==================================================
Dexcom to Nightscout Sync - OAuth Setup
==================================================

✓ Client ID: xxxxxxxx
✓ Redirect URI: http://localhost:8080/callback
✓ API Environment: Production

Step 1: Authorize the application
--------------------------------------------------
Opening your web browser to authorize...
✓ Local server started on port 8080
⏳ Waiting for authorization...

✓ Authorization code received

Step 2: Exchange authorization code for tokens
--------------------------------------------------
⏳ Requesting access token and refresh token...

✓ Tokens received successfully!

==================================================
Setup Complete!
==================================================

Add this to your .env file:
--------------------------------------------------
DEXCOM_REFRESH_TOKEN=eyJhbGciOi...very_long_string...
--------------------------------------------------
```

### 3.4 Save Refresh Token

Copy the refresh token and add it to your `.env` file:

```env
DEXCOM_REFRESH_TOKEN=eyJhbGciOi...paste_the_full_token_here...
```

**Save the file.**

---

## Step 4: Start the Service

### 4.1 Build and Start

```bash
docker-compose up -d
```

This will:
1. Build the Docker image
2. Start the container
3. Run in background (detached mode)

### 4.2 Check Logs

```bash
docker-compose logs -f
```

**Expected output:**
```
dexcom-nightscout-sync  | Starting Dexcom to Nightscout sync service...
dexcom-nightscout-sync  | Configuration validated. Syncing every 5 minutes
dexcom-nightscout-sync  | Nightscout URL: https://your-site.com
dexcom-nightscout-sync  | Dexcom API: Production
dexcom-nightscout-sync  | Sync settings: Glucose=True, Insulin=True, ...
dexcom-nightscout-sync  | Testing Nightscout connection...
dexcom-nightscout-sync  | Successfully connected to Nightscout
dexcom-nightscout-sync  | === Starting sync cycle ===
dexcom-nightscout-sync  | Dexcom API client initialized
dexcom-nightscout-sync  | Fetching glucose readings from Dexcom...
dexcom-nightscout-sync  | Posting 288 glucose readings to Nightscout...
dexcom-nightscout-sync  | Successfully synced 288 glucose readings
dexcom-nightscout-sync  | Fetching calibrations from Dexcom...
dexcom-nightscout-sync  | Fetching events from Dexcom...
dexcom-nightscout-sync  | Posting 12 events to Nightscout...
dexcom-nightscout-sync  | Successfully synced 12 events
dexcom-nightscout-sync  | === Sync cycle completed ===
```

Press `Ctrl+C` to exit logs (container keeps running).

### 4.3 Verify in Nightscout

1. Open your Nightscout site
2. Check for recent glucose readings
3. Go to Treatments - you should see:
   - Insulin doses
   - Carb entries  
   - Calibrations
   - Other events
   - System markers (DexcomSync-StateMarker, etc.)

---

## Troubleshooting

### OAuth Setup Issues

**Problem:** Browser doesn't open
```
Solution: Manually copy the URL from terminal and paste in browser
```

**Problem:** "Port 8080 already in use"
```
Solution: 
1. Stop any process using port 8080
2. Or change DEXCOM_REDIRECT_URI to use different port
   Example: http://localhost:8081/callback
   (Remember to update in Dexcom Developer Portal too!)
```

**Problem:** "Invalid redirect_uri"
```
Solution:
1. Check redirect URI in .env matches EXACTLY with Developer Portal
2. Common mistake: http vs https, trailing slash, port number
3. Update in Developer Portal if needed
```

**Problem:** "Authorization denied"
```
Solution:
1. Make sure you're using correct Dexcom account
2. Check application is approved in Developer Portal
3. Try revoking access in Dexcom account settings and re-authorize
```

### Docker Issues

**Problem:** "Cannot connect to Docker daemon"
```
Solution:
1. Make sure Docker is running
2. On Mac: Open Docker Desktop
3. On Linux: sudo systemctl start docker
```

**Problem:** Container exits immediately
```
Solution:
1. Check logs: docker-compose logs
2. Look for error messages
3. Usually missing environment variables
```

### Sync Issues

**Problem:** No data appearing in Nightscout
```
Check:
1. docker-compose logs -f
2. Verify NIGHTSCOUT_URL and NIGHTSCOUT_API_SECRET
3. Check you have data in Dexcom app for the lookback period
4. Try reducing LOOKBACK_HOURS to 1 for testing
```

**Problem:** "Failed to refresh access token"
```
Solution:
1. Refresh token may have expired (90 days)
2. Re-run: python3 oauth_setup.py
3. Update DEXCOM_REFRESH_TOKEN in .env
4. Restart: docker-compose restart
```

**Problem:** Some events not syncing
```
Check:
1. Verify SYNC_* variables in .env are set to true
2. Make sure you've logged those events in Dexcom app
3. Check LOOKBACK_HOURS covers when events were created
```

---

## Maintenance

### Token Refresh

**Access tokens** - Auto-refreshed every 2 hours (automatic)
**Refresh tokens** - Valid for 90 days, auto-renewed (automatic)

You should **never** need to manually refresh unless:
- You revoked access in Dexcom account
- Refresh token expired (90+ days no sync)
- Changed Dexcom account password

### Monitoring

Check sync status:
```bash
docker-compose logs --tail=100
```

Check if container is running:
```bash
docker-compose ps
```

### Updates

To update to a newer version:
```bash
git pull  # if using git
docker-compose down
docker-compose up -d --build
```

---

## Next Steps

### Fine-Tune Configuration

Edit `.env` to customize:
- Sync interval (how often)
- Lookback hours (how far back)
- Which events to sync
- Special options

Then restart:
```bash
docker-compose restart
```

### Monitor Your Nightscout

1. Check Treatments tab for all events
2. Look for the sync state marker
3. Verify glucose readings are current
4. Check device markers if enabled

### Enable Nightscout Plugins

Consider enabling these Nightscout plugins:
- **SAGE** - Sensor Age (works with sensor tracking)
- **CAGE** - Cannula Age (if using pump)
- **IAGE** - Insulin Age

---

## Quick Reference

**View logs:**
```bash
docker-compose logs -f
```

**Restart service:**
```bash
docker-compose restart
```

**Stop service:**
```bash
docker-compose down
```

**Re-authorize (new token):**
```bash
python3 oauth_setup.py
# Copy new token to .env
docker-compose restart
```

**Check configuration:**
```bash
cat .env | grep DEXCOM_
```

---

## Support

If you're stuck:
1. Check logs carefully
2. Review this guide
3. Verify all credentials
4. Try sandbox mode for testing
5. Check Dexcom Developer Portal status

**Common gotchas:**
- Redirect URI must match exactly
- Refresh token is VERY long string
- API Secret from Nightscout, not password
- Docker must be running
- Port 8080 must be free during OAuth setup

---

## Success!

Once running, you should see:
- ✅ Glucose readings every 5 minutes
- ✅ All events synced from Dexcom
- ✅ Automatic token refresh
- ✅ Device change tracking
- ✅ Complete diabetes data in one place

**Congratulations!** 🎉

Your Dexcom data is now automatically syncing to Nightscout using the official API.
