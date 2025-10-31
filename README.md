# Dexcom to Nightscout Sync - Official Dexcom API

Docker container that automatically syncs **ALL** Dexcom data to your Nightscout site using the **official Dexcom Developer API** with OAuth2 authentication.

## ✨ Why This Version is Better

### Using Official Dexcom Developer API
- ✅ **Complete data access** - ALL event types available
- ✅ **Officially supported** by Dexcom
- ✅ **More reliable** than Share API
- ✅ **Better performance** and rate limits
- ✅ **OAuth2 secure authentication**

### What Actually Syncs Now
- ✅ **Glucose readings** - Continuous CGM data (EGVs)
- ✅ **Insulin events** - Actual insulin doses you log in Dexcom
- ✅ **Carb events** - Actual carbs you log in Dexcom  
- ✅ **Exercise events** - Actual exercise you log in Dexcom
- ✅ **Calibrations** - Fingerstick meter readings
- ✅ **Health events** - Illness, stress, etc.
- ✅ **Notes** - Any notes you add in Dexcom
- ✅ **Device information** - Transmitter ID and changes
- ✅ **Sensor tracking** - Automatic sensor change detection

## Prerequisites

1. **Dexcom Developer Account** - Register at https://developer.dexcom.com/
2. **Create an Application** in the Dexcom Developer Portal
3. **Docker and Docker Compose** installed
4. **Nightscout site** with API access

## Initial Setup

### Step 1: Register with Dexcom Developer Portal

1. Go to https://developer.dexcom.com/
2. Create an account or log in
3. Create a new application
4. Set **Redirect URI** to: `http://localhost:8080/callback`
5. Note your **Client ID** and **Client Secret**

### Step 2: Configure Environment

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your Dexcom Developer credentials:
   ```env
   DEXCOM_CLIENT_ID=your_client_id_from_developer_portal
   DEXCOM_CLIENT_SECRET=your_client_secret_from_developer_portal
   DEXCOM_REDIRECT_URI=http://localhost:8080/callback
   # Leave DEXCOM_REFRESH_TOKEN empty for now
   DEXCOM_REFRESH_TOKEN=
   ```

3. Add your Nightscout credentials:
   ```env
   NIGHTSCOUT_URL=https://your-nightscout-site.herokuapp.com
   NIGHTSCOUT_API_SECRET=your_nightscout_api_secret
   ```

### Step 3: Get Your Refresh Token

Run the OAuth setup script to authorize the application:

```bash
python3 oauth_setup.py
```

This will:
1. Open your web browser
2. Ask you to log in to Dexcom
3. Request permission to access your data
4. Capture the authorization and get a refresh token
5. Display the refresh token

**Copy the refresh token** and add it to your `.env` file:
```env
DEXCOM_REFRESH_TOKEN=your_refresh_token_here
```

### Step 4: Start the Sync Service

```bash
docker-compose up -d
```

Check the logs:
```bash
docker-compose logs -f
```

You should see:
```
✓ Configuration validated
✓ Successfully connected to Nightscout
✓ Dexcom API client initialized
✓ Fetching glucose readings...
✓ Successfully synced X glucose readings
```

## Configuration

### Core Settings

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DEXCOM_CLIENT_ID` | Your Client ID from developer portal | - | Yes |
| `DEXCOM_CLIENT_SECRET` | Your Client Secret from developer portal | - | Yes |
| `DEXCOM_REDIRECT_URI` | OAuth callback URL | `http://localhost:8080/callback` | No |
| `DEXCOM_REFRESH_TOKEN` | OAuth refresh token (from setup) | - | Yes |
| `DEXCOM_SANDBOX` | Use sandbox environment for testing | `false` | No |
| `NIGHTSCOUT_URL` | Your Nightscout site URL | - | Yes |
| `NIGHTSCOUT_API_SECRET` | Your Nightscout API secret | - | Yes |
| `SYNC_INTERVAL_MINUTES` | How often to sync (minutes) | `5` | No |
| `LOOKBACK_HOURS` | How far back to sync data (hours) | `24` | No |

### Event Type Toggles

Control exactly what data syncs:

| Variable | Description | Default |
|----------|-------------|---------|
| `SYNC_GLUCOSE` | Glucose readings (CGM data) | `true` |
| `SYNC_INSULIN` | Insulin doses | `true` |
| `SYNC_CARBS` | Carb/meal entries | `true` |
| `SYNC_EXERCISE` | Exercise events | `true` |
| `SYNC_CALIBRATIONS` | Fingerstick meter readings | `true` |
| `SYNC_HEALTH_EVENTS` | Health events (illness, stress, etc.) | `true` |
| `SYNC_NOTES` | Notes from Dexcom app | `true` |

### Special Options

| Variable | Description | Default |
|----------|-------------|---------|
| `INSULIN_AS_NOTE` | Log insulin as notes instead of treatments | `false` |
| `TRACK_TRANSMITTER_CHANGES` | Detect transmitter ID changes | `true` |
| `TRACK_SENSOR_CHANGES` | Detect sensor changes | `true` |

## Features Explained

### All Event Types Now Work!

Unlike the Share API (pydexcom), the official API gives us **everything**:

**Insulin** - Actual doses you log in Dexcom app
```
Event Type: Insulin (or Note if INSULIN_AS_NOTE=true)
Insulin: 5.0 units
```

**Carbs** - Actual carbs you log in Dexcom app
```
Event Type: Carb Correction
Carbs: 45g
```

**Exercise** - Actual exercise you log in Dexcom app
```
Event Type: Exercise
Duration: 30 min
```

**Calibrations** - Fingerstick readings
```
Event Type: BG Check
Glucose: 120 mg/dL
Glucose Type: Finger
```

**Health Events** - Things like illness, stress
```
Event Type: Note
Notes: 🏥 Health: Illness
```

**Notes** - Any notes from Dexcom
```
Event Type: Note
Notes: 📝 Your note text
```

**Device Tracking** - Transmitter changes detected
```
Event Type: Note
Notes: 🔧 Transmitter Changed: ABC123 → XYZ789
```

### OAuth Token Management

- **Automatic token refresh** - No manual intervention needed
- **Stored in Nightscout** - Stateless container design
- **Secure** - OAuth2 industry standard

### Stateless Design

All state stored in Nightscout as markers:
- `DexcomSync-StateMarker` - Last sync timestamp
- `DexcomSync-TokenStorage` - OAuth refresh token (encrypted by Nightscout)
- `DexcomSync-TransmitterID` - Current transmitter
- `DexcomSync-SensorSession` - Current sensor start

## Docker Commands

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# View logs
docker-compose logs -f

# Restart
docker-compose restart

# Rebuild after updates
docker-compose up -d --build
```

## Troubleshooting

### "No refresh token available"
**Solution:** Run `python3 oauth_setup.py` to get your refresh token

### "Failed to refresh access token"
**Possible causes:**
- Refresh token expired (90 days)
- Dexcom account password changed
- Application revoked in Dexcom account settings

**Solution:** Run `python3 oauth_setup.py` again to get a new token

### "Authorization failed" during setup
**Check:**
- Client ID and Client Secret are correct
- Redirect URI matches exactly: `http://localhost:8080/callback`
- Port 8080 is not in use
- Using correct Dexcom account

### No data syncing
**Check logs first:**
```bash
docker-compose logs -f
```

**Common issues:**
- No data in Dexcom app for the lookback period
- Event types disabled (check SYNC_* variables)
- OAuth token needs refresh

### "Invalid client credentials"
**Solution:**
- Verify Client ID and Client Secret from developer portal
- Make sure you're using the production API (not sandbox) unless DEXCOM_SANDBOX=true

## API Rate Limits

The Dexcom API has rate limits:
- Default sync interval (5 minutes) is well within limits
- Don't set SYNC_INTERVAL_MINUTES below 1
- Lookback period doesn't affect rate limits

## Security

- **OAuth2** - Industry standard secure authentication
- **Refresh tokens** - Stored encrypted in Nightscout
- **No passwords** - Never stored or transmitted
- **Scopes** - Only requests data access, not account control

## Sandbox vs Production

**Sandbox** (for testing):
```env
DEXCOM_SANDBOX=true
```
- Use sandbox credentials from developer portal
- Fake/test data only
- For development and testing

**Production** (real data):
```env
DEXCOM_SANDBOX=false  # or omit
```
- Use production credentials
- Real CGM and event data
- For actual diabetes management

## Token Lifecycle

1. **Initial Authorization** - Run oauth_setup.py once
2. **Access Token** - Valid for 2 hours, auto-refreshed
3. **Refresh Token** - Valid for 90 days, auto-renewed
4. **Re-authorization** - Only if token expires or is revoked

The service automatically:
- Refreshes access tokens before expiry
- Updates refresh tokens when renewed
- Stores new tokens in Nightscout

## Migration from Share API (pydexcom)

If you were using the old pydexcom version:

**What's Different:**
- ❌ No more username/password
- ✅ OAuth2 with Client ID/Secret
- ✅ ALL event types now work
- ✅ Official API support
- ✅ Better reliability

**Migration Steps:**
1. Register at developer.dexcom.com
2. Create application, get Client ID/Secret
3. Run oauth_setup.py
4. Update .env with new credentials
5. Rebuild: `docker-compose up -d --build`

## Support

**Issues:**
1. Check logs: `docker-compose logs -f`
2. Verify .env configuration
3. Test OAuth: run `python3 oauth_setup.py` again
4. Check Dexcom Developer Portal for app status

**Dexcom Developer Resources:**
- Portal: https://developer.dexcom.com/
- Documentation: https://developer.dexcom.com/overview
- Support: developer@dexcom.com

## License

This project interfaces with Dexcom's official API. See Dexcom's Developer Terms of Service.

## Disclaimer

This is an unofficial integration. Use at your own risk. Always verify your data and consult healthcare professionals for medical decisions.
