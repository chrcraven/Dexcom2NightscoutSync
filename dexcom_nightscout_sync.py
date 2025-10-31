#!/usr/bin/env python3
"""
Dexcom to Nightscout Sync Script - Using Official Dexcom Developer API
Syncs glucose readings, insulin, carbs, calibrations, and other events from Dexcom to Nightscout
"""

import os
import sys
import time
import logging
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import requests
from requests.auth import HTTPBasicAuth

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DexcomAPIClient:
    """Client for Dexcom Developer API with OAuth2 authentication"""
    
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str, 
                 refresh_token: str = None, sandbox: bool = False):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.refresh_token = refresh_token
        self.access_token = None
        self.token_expires_at = None
        
        # API endpoints
        if sandbox:
            self.api_base = "https://sandbox-api.dexcom.com"
            self.auth_base = "https://sandbox-api.dexcom.com"
        else:
            self.api_base = "https://api.dexcom.com"
            self.auth_base = "https://api.dexcom.com"
    
    def get_authorization_url(self) -> str:
        """Generate the OAuth2 authorization URL for initial setup"""
        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': 'offline_access'  # Request refresh token
        }
        
        url = f"{self.auth_base}/v2/oauth2/login"
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        return f"{url}?{query_string}"
    
    def exchange_code_for_token(self, authorization_code: str) -> Dict:
        """Exchange authorization code for access token and refresh token"""
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'code': authorization_code,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri
        }
        
        response = requests.post(
            f"{self.auth_base}/v2/oauth2/token",
            data=data,
            timeout=30
        )
        response.raise_for_status()
        
        token_data = response.json()
        self.access_token = token_data['access_token']
        self.refresh_token = token_data['refresh_token']
        self.token_expires_at = datetime.now() + timedelta(seconds=token_data['expires_in'])
        
        return token_data
    
    def refresh_access_token(self) -> Dict:
        """Refresh the access token using the refresh token"""
        if not self.refresh_token:
            raise ValueError("No refresh token available")
        
        data = {
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'refresh_token': self.refresh_token,
            'grant_type': 'refresh_token',
            'redirect_uri': self.redirect_uri
        }
        
        response = requests.post(
            f"{self.auth_base}/v2/oauth2/token",
            data=data,
            timeout=30
        )
        response.raise_for_status()
        
        token_data = response.json()
        self.access_token = token_data['access_token']
        self.refresh_token = token_data['refresh_token']
        self.token_expires_at = datetime.now() + timedelta(seconds=token_data['expires_in'])
        
        logger.info("Access token refreshed successfully")
        return token_data
    
    def ensure_valid_token(self):
        """Ensure we have a valid access token, refreshing if necessary"""
        if not self.access_token or not self.token_expires_at:
            if self.refresh_token:
                self.refresh_access_token()
            else:
                raise ValueError("No access token and no refresh token available. Please run initial setup.")
        
        # Refresh if token expires in less than 5 minutes
        if datetime.now() >= self.token_expires_at - timedelta(minutes=5):
            self.refresh_access_token()
    
    def get_headers(self) -> Dict[str, str]:
        """Get HTTP headers with authorization"""
        self.ensure_valid_token()
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
    
    def get_glucose_readings(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get estimated glucose values (EGVs) - CGM readings"""
        params = {
            'startDate': start_date.isoformat() + 'Z',
            'endDate': end_date.isoformat() + 'Z'
        }
        
        response = requests.get(
            f"{self.api_base}/v3/users/self/egvs",
            headers=self.get_headers(),
            params=params,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return data.get('records', [])
    
    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get events (insulin, carbs, exercise, health, notes)"""
        params = {
            'startDate': start_date.isoformat() + 'Z',
            'endDate': end_date.isoformat() + 'Z'
        }
        
        response = requests.get(
            f"{self.api_base}/v3/users/self/events",
            headers=self.get_headers(),
            params=params,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return data.get('records', [])
    
    def get_calibrations(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calibration data - meter readings"""
        params = {
            'startDate': start_date.isoformat() + 'Z',
            'endDate': end_date.isoformat() + 'Z'
        }
        
        response = requests.get(
            f"{self.api_base}/v3/users/self/calibrations",
            headers=self.get_headers(),
            params=params,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return data.get('records', [])
    
    def get_devices(self) -> List[Dict]:
        """Get device information including transmitter details"""
        response = requests.get(
            f"{self.api_base}/v3/users/self/devices",
            headers=self.get_headers(),
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return data.get('records', [])


class DexcomNightscoutSync:
    def __init__(self):
        # Dexcom API credentials
        self.dexcom_client_id = os.getenv('DEXCOM_CLIENT_ID')
        self.dexcom_client_secret = os.getenv('DEXCOM_CLIENT_SECRET')
        self.dexcom_redirect_uri = os.getenv('DEXCOM_REDIRECT_URI', 'http://localhost:8080/callback')
        self.dexcom_refresh_token = os.getenv('DEXCOM_REFRESH_TOKEN')
        self.dexcom_sandbox = os.getenv('DEXCOM_SANDBOX', 'false').lower() == 'true'
        
        # Nightscout configuration
        self.nightscout_url = os.getenv('NIGHTSCOUT_URL')
        self.nightscout_api_secret = os.getenv('NIGHTSCOUT_API_SECRET')
        
        # Sync configuration
        self.sync_interval = int(os.getenv('SYNC_INTERVAL_MINUTES', '5'))
        self.lookback_hours = int(os.getenv('LOOKBACK_HOURS', '24'))
        
        # Event type toggles
        self.sync_glucose = os.getenv('SYNC_GLUCOSE', 'true').lower() == 'true'
        self.sync_insulin = os.getenv('SYNC_INSULIN', 'true').lower() == 'true'
        self.sync_carbs = os.getenv('SYNC_CARBS', 'true').lower() == 'true'
        self.sync_exercise = os.getenv('SYNC_EXERCISE', 'true').lower() == 'true'
        self.sync_calibrations = os.getenv('SYNC_CALIBRATIONS', 'true').lower() == 'true'
        self.sync_health_events = os.getenv('SYNC_HEALTH_EVENTS', 'true').lower() == 'true'
        self.sync_notes = os.getenv('SYNC_NOTES', 'true').lower() == 'true'
        
        # Special formatting options
        self.insulin_as_note = os.getenv('INSULIN_AS_NOTE', 'false').lower() == 'true'
        
        # Device change tracking
        self.track_transmitter_changes = os.getenv('TRACK_TRANSMITTER_CHANGES', 'true').lower() == 'true'
        self.track_sensor_changes = os.getenv('TRACK_SENSOR_CHANGES', 'true').lower() == 'true'
        
        # Sync state markers
        self.sync_marker_note = 'DexcomSync-StateMarker'
        self.token_marker_note = 'DexcomSync-TokenStorage'
        self.transmitter_marker_note = 'DexcomSync-TransmitterID'
        self.sensor_marker_note = 'DexcomSync-SensorSession'
        
        self.validate_config()
        self.dexcom_client = None
    
    def validate_config(self):
        """Validate required environment variables"""
        required_vars = {
            'DEXCOM_CLIENT_ID': self.dexcom_client_id,
            'DEXCOM_CLIENT_SECRET': self.dexcom_client_secret,
            'NIGHTSCOUT_URL': self.nightscout_url,
            'NIGHTSCOUT_API_SECRET': self.nightscout_api_secret
        }
        
        missing = [var for var, val in required_vars.items() if not val]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        
        if not self.dexcom_refresh_token:
            logger.warning("No DEXCOM_REFRESH_TOKEN provided. You'll need to complete initial OAuth setup.")
        
        # Ensure Nightscout URL doesn't end with /
        if self.nightscout_url.endswith('/'):
            self.nightscout_url = self.nightscout_url[:-1]
        
        logger.info(f"Configuration validated. Syncing every {self.sync_interval} minutes")
        logger.info(f"Nightscout URL: {self.nightscout_url}")
        logger.info(f"Dexcom API: {'Sandbox' if self.dexcom_sandbox else 'Production'}")
        logger.info(f"Sync settings: Glucose={self.sync_glucose}, Insulin={self.sync_insulin}, "
                   f"Carbs={self.sync_carbs}, Exercise={self.sync_exercise}, "
                   f"Calibrations={self.sync_calibrations}, Health={self.sync_health_events}, "
                   f"Notes={self.sync_notes}")
        logger.info(f"Special options: Insulin as Note={self.insulin_as_note}")
        logger.info(f"Device tracking: Transmitter={self.track_transmitter_changes}, "
                   f"Sensor={self.track_sensor_changes}")
    
    def initialize_dexcom_client(self):
        """Initialize Dexcom API client with stored or provided refresh token"""
        # Try to get refresh token from Nightscout if not provided
        if not self.dexcom_refresh_token:
            self.dexcom_refresh_token = self.get_stored_refresh_token()
        
        if not self.dexcom_refresh_token:
            raise ValueError(
                "No refresh token available. Please complete OAuth setup first.\n"
                "Run the setup script or set DEXCOM_REFRESH_TOKEN environment variable."
            )
        
        self.dexcom_client = DexcomAPIClient(
            client_id=self.dexcom_client_id,
            client_secret=self.dexcom_client_secret,
            redirect_uri=self.dexcom_redirect_uri,
            refresh_token=self.dexcom_refresh_token,
            sandbox=self.dexcom_sandbox
        )
        
        logger.info("Dexcom API client initialized")
    
    def get_nightscout_headers(self) -> Dict[str, str]:
        """Get headers for Nightscout API requests"""
        return {
            'API-SECRET': self.nightscout_api_secret,
            'Content-Type': 'application/json'
        }
    
    def get_marker_from_nightscout(self, marker_note: str) -> Optional[Dict]:
        """Retrieve a specific marker from Nightscout"""
        try:
            response = requests.get(
                f"{self.nightscout_url}/api/v1/treatments",
                headers=self.get_nightscout_headers(),
                params={'find[notes]': marker_note, 'count': 1},
                timeout=30
            )
            response.raise_for_status()
            
            treatments = response.json()
            return treatments[0] if treatments else None
        except Exception as e:
            logger.warning(f"Could not retrieve marker '{marker_note}': {e}")
            return None
    
    def update_marker_in_nightscout(self, marker_note: str, data: Dict):
        """Update or create a marker in Nightscout"""
        try:
            existing = self.get_marker_from_nightscout(marker_note)
            
            marker = {
                'eventType': 'Note',
                'notes': marker_note,
                'enteredBy': 'DexcomSync',
                'duration': 0,
                **data
            }
            
            if existing:
                response = requests.put(
                    f"{self.nightscout_url}/api/v1/treatments/{existing['_id']}",
                    json=marker,
                    headers=self.get_nightscout_headers(),
                    timeout=30
                )
            else:
                response = requests.post(
                    f"{self.nightscout_url}/api/v1/treatments",
                    json=[marker],
                    headers=self.get_nightscout_headers(),
                    timeout=30
                )
            
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Failed to update marker '{marker_note}': {e}")
    
    def get_stored_refresh_token(self) -> Optional[str]:
        """Get refresh token stored in Nightscout"""
        marker = self.get_marker_from_nightscout(self.token_marker_note)
        if marker:
            return marker.get('reason')
        return None
    
    def store_refresh_token(self, refresh_token: str):
        """Store refresh token in Nightscout for stateless operation"""
        self.update_marker_in_nightscout(
            self.token_marker_note,
            {
                'created_at': datetime.now().isoformat(),
                'reason': refresh_token
            }
        )
        logger.info("Refresh token stored in Nightscout")
    
    def sync_glucose_readings(self):
        """Sync glucose readings from Dexcom to Nightscout"""
        if not self.sync_glucose:
            logger.debug("Glucose sync is disabled")
            return
        
        try:
            logger.info("Fetching glucose readings from Dexcom...")
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(hours=self.lookback_hours)
            
            readings = self.dexcom_client.get_glucose_readings(start_date, end_date)
            
            if not readings:
                logger.info("No glucose readings found")
                return
            
            # Convert to Nightscout format
            entries = []
            for reading in readings:
                # Parse ISO datetime
                dt = datetime.fromisoformat(reading['systemTime'].replace('Z', '+00:00'))
                
                entry = {
                    'type': 'sgv',
                    'sgv': reading['value'],
                    'date': int(dt.timestamp() * 1000),
                    'dateString': reading['systemTime'],
                    'direction': reading.get('trend', 'Flat')
                }
                entries.append(entry)
            
            if entries:
                logger.info(f"Posting {len(entries)} glucose readings to Nightscout...")
                response = requests.post(
                    f"{self.nightscout_url}/api/v1/entries",
                    json=entries,
                    headers=self.get_nightscout_headers(),
                    timeout=30
                )
                response.raise_for_status()
                logger.info(f"Successfully synced {len(entries)} glucose readings")
        
        except Exception as e:
            logger.error(f"Error syncing glucose readings: {e}")
    
    def sync_events(self):
        """Sync events (insulin, carbs, exercise, etc.) from Dexcom to Nightscout"""
        try:
            logger.info("Fetching events from Dexcom...")
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(hours=self.lookback_hours)
            
            events = self.dexcom_client.get_events(start_date, end_date)
            
            if not events:
                logger.info("No events found")
                return
            
            treatments = []
            
            for event in events:
                event_type = event.get('eventType', '').lower()
                dt = datetime.fromisoformat(event['systemTime'].replace('Z', '+00:00'))
                created_at = event['systemTime']
                
                # Insulin events
                if event_type == 'insulin' and self.sync_insulin:
                    value = event.get('value', 0)
                    
                    if self.insulin_as_note:
                        treatment = {
                            'eventType': 'Note',
                            'notes': f'💉 Insulin: {value}U',
                            'created_at': created_at,
                            'enteredBy': 'Dexcom',
                            'reason': f'Insulin dose from Dexcom: {value} units'
                        }
                    else:
                        treatment = {
                            'eventType': 'Insulin',
                            'insulin': value,
                            'created_at': created_at,
                            'enteredBy': 'Dexcom',
                            'notes': f'Dexcom insulin: {value}U'
                        }
                    treatments.append(treatment)
                
                # Carb events
                elif event_type == 'carbs' and self.sync_carbs:
                    value = event.get('value', 0)
                    treatment = {
                        'eventType': 'Carb Correction',
                        'carbs': value,
                        'created_at': created_at,
                        'enteredBy': 'Dexcom',
                        'notes': f'Dexcom carbs: {value}g'
                    }
                    treatments.append(treatment)
                
                # Exercise events
                elif event_type == 'exercise' and self.sync_exercise:
                    duration = event.get('value', 0)
                    treatment = {
                        'eventType': 'Exercise',
                        'duration': duration,
                        'created_at': created_at,
                        'enteredBy': 'Dexcom',
                        'notes': f'Dexcom exercise: {duration} min'
                    }
                    treatments.append(treatment)
                
                # Health events
                elif event_type == 'health' and self.sync_health_events:
                    sub_type = event.get('eventSubType', 'Health')
                    treatment = {
                        'eventType': 'Note',
                        'notes': f'🏥 Health: {sub_type}',
                        'created_at': created_at,
                        'enteredBy': 'Dexcom',
                        'reason': event.get('value', sub_type)
                    }
                    treatments.append(treatment)
                
                # Note events
                elif event_type == 'notes' and self.sync_notes:
                    note_text = event.get('value', 'Note from Dexcom')
                    treatment = {
                        'eventType': 'Note',
                        'notes': f'📝 {note_text}',
                        'created_at': created_at,
                        'enteredBy': 'Dexcom'
                    }
                    treatments.append(treatment)
            
            if treatments:
                logger.info(f"Posting {len(treatments)} events to Nightscout...")
                response = requests.post(
                    f"{self.nightscout_url}/api/v1/treatments",
                    json=treatments,
                    headers=self.get_nightscout_headers(),
                    timeout=30
                )
                response.raise_for_status()
                logger.info(f"Successfully synced {len(treatments)} events")
            else:
                logger.info("No events to sync (all disabled or no matching types)")
        
        except Exception as e:
            logger.error(f"Error syncing events: {e}")
    
    def sync_calibrations(self):
        """Sync calibrations from Dexcom to Nightscout"""
        if not self.sync_calibrations:
            logger.debug("Calibration sync is disabled")
            return
        
        try:
            logger.info("Fetching calibrations from Dexcom...")
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(hours=self.lookback_hours)
            
            calibrations = self.dexcom_client.get_calibrations(start_date, end_date)
            
            if not calibrations:
                logger.info("No calibrations found")
                return
            
            treatments = []
            for cal in calibrations:
                dt = datetime.fromisoformat(cal['systemTime'].replace('Z', '+00:00'))
                
                treatment = {
                    'eventType': 'BG Check',
                    'glucose': cal['value'],
                    'glucoseType': 'Finger',
                    'units': cal.get('unit', 'mg/dL'),
                    'created_at': cal['systemTime'],
                    'enteredBy': 'Dexcom',
                    'notes': f'Dexcom calibration: {cal["value"]} {cal.get("unit", "mg/dL")}'
                }
                treatments.append(treatment)
            
            if treatments:
                logger.info(f"Posting {len(treatments)} calibrations to Nightscout...")
                response = requests.post(
                    f"{self.nightscout_url}/api/v1/treatments",
                    json=treatments,
                    headers=self.get_nightscout_headers(),
                    timeout=30
                )
                response.raise_for_status()
                logger.info(f"Successfully synced {len(treatments)} calibrations")
        
        except Exception as e:
            logger.error(f"Error syncing calibrations: {e}")
    
    def check_device_changes(self):
        """Check for transmitter and sensor changes"""
        if not (self.track_transmitter_changes or self.track_sensor_changes):
            return
        
        try:
            devices = self.dexcom_client.get_devices()
            
            if not devices:
                return
            
            # Get the most recent transmitter device
            transmitters = [d for d in devices if d.get('deviceType') == 'transmitter']
            
            if transmitters and self.track_transmitter_changes:
                latest_transmitter = transmitters[0]
                transmitter_id = latest_transmitter.get('transmitterId')
                
                if transmitter_id:
                    marker = self.get_marker_from_nightscout(self.transmitter_marker_note)
                    
                    if marker:
                        old_id = marker.get('reason', '').replace('Transmitter ID: ', '')
                        
                        if old_id and old_id != transmitter_id:
                            logger.info(f"Transmitter change detected: {old_id} → {transmitter_id}")
                            
                            notification = {
                                'eventType': 'Note',
                                'notes': f'🔧 Transmitter Changed: {old_id} → {transmitter_id}',
                                'created_at': datetime.now().isoformat(),
                                'enteredBy': 'DexcomSync',
                                'reason': f'Transmitter ID changed from {old_id} to {transmitter_id}'
                            }
                            
                            response = requests.post(
                                f"{self.nightscout_url}/api/v1/treatments",
                                json=[notification],
                                headers=self.get_nightscout_headers(),
                                timeout=30
                            )
                            response.raise_for_status()
                            logger.info("Transmitter change notification posted")
                    
                    self.update_marker_in_nightscout(
                        self.transmitter_marker_note,
                        {
                            'created_at': datetime.now().isoformat(),
                            'reason': f'Transmitter ID: {transmitter_id}'
                        }
                    )
        
        except Exception as e:
            logger.error(f"Error checking device changes: {e}")
    
    def test_nightscout_connection(self):
        """Test connection to Nightscout"""
        try:
            logger.info("Testing Nightscout connection...")
            response = requests.get(
                f"{self.nightscout_url}/api/v1/status",
                headers=self.get_nightscout_headers(),
                timeout=10
            )
            response.raise_for_status()
            logger.info("Successfully connected to Nightscout")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Nightscout: {e}")
            return False
    
    def sync_once(self):
        """Perform a single sync operation"""
        logger.info("=== Starting sync cycle ===")
        
        try:
            if not self.dexcom_client:
                self.initialize_dexcom_client()
            
            # Check for device changes
            self.check_device_changes()
            
            # Sync data types
            self.sync_glucose_readings()
            self.sync_calibrations()
            self.sync_events()
            
            # Update sync state
            current_time = datetime.now()
            self.update_marker_in_nightscout(
                self.sync_marker_note,
                {
                    'created_at': current_time.isoformat(),
                    'reason': f'Last sync completed at {current_time.strftime("%Y-%m-%d %H:%M:%S")}'
                }
            )
            
            # Store refresh token if it was updated
            if self.dexcom_client.refresh_token != self.dexcom_refresh_token:
                self.store_refresh_token(self.dexcom_client.refresh_token)
                self.dexcom_refresh_token = self.dexcom_client.refresh_token
            
            logger.info("=== Sync cycle completed ===")
        except Exception as e:
            logger.error(f"Error during sync cycle: {e}")
    
    def run(self):
        """Main run loop"""
        logger.info("Starting Dexcom to Nightscout sync service...")
        
        # Test Nightscout connection
        if not self.test_nightscout_connection():
            logger.error("Cannot connect to Nightscout. Exiting.")
            sys.exit(1)
        
        # Initial sync
        self.sync_once()
        
        # Continuous sync loop
        while True:
            try:
                time.sleep(self.sync_interval * 60)
                self.sync_once()
            except KeyboardInterrupt:
                logger.info("Received interrupt signal. Shutting down...")
                break
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                time.sleep(60)


def main():
    sync = DexcomNightscoutSync()
    sync.run()


if __name__ == "__main__":
    main()
