# API Switch: Share API → Official Dexcom Developer API

## Why We Switched

### The Problem with pydexcom (Share API)

The original implementation used **pydexcom**, which accesses Dexcom's Share API (designed for sharing glucose with followers). Investigation revealed:

**Only supports glucose readings:**
```python
['get_current_glucose_reading', 'get_glucose_readings', 'get_latest_glucose_reading']
```

**Missing all treatment data:**
- ❌ No insulin events
- ❌ No carb events
- ❌ No exercise events
- ❌ No calibrations
- ❌ No device information
- ❌ No health events
- ❌ No notes

The Share API was **never designed** to expose treatment data - only CGM readings for followers.

### The Solution: Official Dexcom Developer API

The **Dexcom Developer API** is the official, comprehensive API that provides:

✅ **Complete data access** - Everything from the Dexcom app
✅ **Officially supported** - By Dexcom, with documentation
✅ **OAuth2 security** - Industry standard authentication
✅ **Better rate limits** - Designed for applications
✅ **Reliable** - Production-ready and maintained

---

## What Changed

### Authentication

**Before (Share API):**
```env
DEXCOM_USERNAME=your_username
DEXCOM_PASSWORD=your_password
DEXCOM_OUS=true/false
```

**Now (Developer API):**
```env
DEXCOM_CLIENT_ID=your_client_id
DEXCOM_CLIENT_SECRET=your_client_secret
DEXCOM_REDIRECT_URI=http://localhost:8080/callback
DEXCOM_REFRESH_TOKEN=your_refresh_token
DEXCOM_SANDBOX=true/false
```

### Setup Process

**Before:**
1. Add username/password to .env
2. Start container
3. Done

**Now:**
1. Register at developer.dexcom.com
2. Create application
3. Run OAuth setup to get token
4. Add credentials to .env
5. Start container

**More steps, but worth it for complete data access!**

### Data Access

| Data Type | Share API | Developer API |
|-----------|-----------|---------------|
| Glucose readings | ✅ | ✅ |
| Insulin events | ❌ | ✅ |
| Carb events | ❌ | ✅ |
| Exercise events | ❌ | ✅ |
| Calibrations | ❌ | ✅ |
| Health events | ❌ | ✅ |
| Notes | ❌ | ✅ |
| Device info | ❌ | ✅ |

### Code Structure

**Before (pydexcom):**
```python
from pydexcom import Dexcom

dexcom = Dexcom(username, password, ous)
readings = dexcom.get_glucose_readings()
# Only glucose available
```

**Now (Official API):**
```python
class DexcomAPIClient:
    def __init__(self, client_id, client_secret, refresh_token):
        # OAuth2 authentication
    
    def get_glucose_readings(self, start, end): ...
    def get_events(self, start, end): ...         # NEW!
    def get_calibrations(self, start, end): ...   # NEW!
    def get_devices(self): ...                     # NEW!
```

---

## Migration Guide

If you're upgrading from the Share API version:

### 1. Get Developer Credentials

1. Go to https://developer.dexcom.com/
2. Register/login
3. Create new application
4. Get Client ID and Client Secret

### 2. Update .env File

**Remove old variables:**
```env
# DELETE THESE:
DEXCOM_USERNAME=...
DEXCOM_PASSWORD=...
DEXCOM_OUS=...
```

**Add new variables:**
```env
# ADD THESE:
DEXCOM_CLIENT_ID=your_client_id
DEXCOM_CLIENT_SECRET=your_client_secret
DEXCOM_REDIRECT_URI=http://localhost:8080/callback
DEXCOM_REFRESH_TOKEN=   # Get from oauth_setup.py
DEXCOM_SANDBOX=false
```

### 3. Run OAuth Setup

```bash
python3 oauth_setup.py
```

Follow the prompts to authorize and get your refresh token.

### 4. Update and Restart

```bash
# Update .env with refresh token
nano .env

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

### 5. Verify

```bash
docker-compose logs -f
```

You should now see:
- Glucose readings (as before)
- **NEW:** Insulin events
- **NEW:** Carb events
- **NEW:** Exercise events
- **NEW:** Calibrations
- **NEW:** Other events

---

## Benefits of the Switch

### 1. Complete Data Sync

**Now syncs everything you enter in Dexcom:**
- Insulin doses
- Meals/carbs
- Exercise
- Meter readings
- Health notes
- Custom notes

**Your Nightscout becomes a complete diabetes diary!**

### 2. Official Support

- Documented API
- Dexcom support available
- Production-ready
- SLA guarantees
- Regular updates

### 3. Better Security

OAuth2 features:
- No passwords stored
- Token-based access
- Automatic refresh
- Revocable access
- Scoped permissions

### 4. Enhanced Features

New capabilities:
- Device tracking (transmitter ID)
- Sensor change detection
- Health event tracking
- Note syncing
- Calibration data

### 5. Future-Proof

The official API will:
- Continue to be supported
- Get new features first
- Have better uptime
- Receive updates

Share API might be deprecated eventually.

---

## Technical Comparison

### API Endpoints

**Share API:**
```
POST https://share2.dexcom.com/ShareWebServices/Services/General/LoginPublisherAccountByName
POST https://share2.dexcom.com/ShareWebServices/Services/Publisher/ReadPublisherLatestGlucoseValues
```

**Developer API:**
```
POST https://api.dexcom.com/v2/oauth2/token
GET  https://api.dexcom.com/v3/users/self/egvs
GET  https://api.dexcom.com/v3/users/self/events
GET  https://api.dexcom.com/v3/users/self/calibrations
GET  https://api.dexcom.com/v3/users/self/devices
```

### Rate Limits

**Share API:**
- Unofficial, undocumented
- Frequently throttled
- No guarantees

**Developer API:**
- Documented rate limits
- Higher limits for apps
- Predictable behavior

### Data Freshness

Both provide same freshness (~5 minutes), but Developer API is more reliable.

---

## FAQ

### Q: Why not use both APIs?

**A:** The Developer API provides everything the Share API does, plus much more. No need for both.

### Q: Is the Developer API free?

**A:** Yes! Free for personal use. Commercial use requires approval.

### Q: Will my old Share API credentials still work?

**A:** Yes, but only with pydexcom for glucose readings. You need Developer API for complete data.

### Q: Can I use my Dexcom login for the Developer API?

**A:** You use your Dexcom account to authorize the OAuth flow, but you need separate Developer Portal credentials (Client ID/Secret).

### Q: Do I need to re-authorize periodically?

**A:** Rarely. Refresh tokens last 90 days and auto-renew. You only need to re-authorize if you revoke access or change passwords.

### Q: Is my data secure?

**A:** Yes! OAuth2 is the same security used by Google, Facebook, etc. More secure than storing passwords.

### Q: What if I can't register for Developer API?

**A:** Developer registration is free and open. If you have issues, contact developer@dexcom.com.

### Q: Can I still use the old version?

**A:** You can, but it will only sync glucose readings. No treatment data.

---

## Comparison Summary

| Feature | Share API (pydexcom) | Developer API |
|---------|----------------------|---------------|
| **Setup** | Simple (username/password) | More steps (OAuth) |
| **Glucose** | ✅ Yes | ✅ Yes |
| **Insulin** | ❌ No | ✅ Yes |
| **Carbs** | ❌ No | ✅ Yes |
| **Exercise** | ❌ No | ✅ Yes |
| **Calibrations** | ❌ No | ✅ Yes |
| **Health Events** | ❌ No | ✅ Yes |
| **Notes** | ❌ No | ✅ Yes |
| **Device Info** | ❌ No | ✅ Yes |
| **Security** | Password-based | OAuth2 |
| **Support** | Unofficial | Official |
| **Documentation** | Reverse-engineered | Full docs |
| **Rate Limits** | Unknown | Documented |
| **Future** | Uncertain | Maintained |

---

## Recommendation

**Strongly recommend switching to the Developer API** for:
1. Complete data access
2. Official support
3. Better reliability
4. Enhanced security
5. Future compatibility

The initial setup is slightly more complex, but worth it for comprehensive diabetes data management.

---

## Need Help?

If you're having trouble with the switch:

1. Review the SETUP_GUIDE.md
2. Check README.md for detailed configuration
3. Run `docker-compose logs -f` to see what's happening
4. Verify all credentials are correct
5. Try sandbox mode first (DEXCOM_SANDBOX=true)

The extra setup steps are a small price for having ALL your diabetes data in one place!
