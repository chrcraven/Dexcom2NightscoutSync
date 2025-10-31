#!/usr/bin/env python3
"""
Dexcom OAuth Setup Script
Helps you get your initial refresh token for the Dexcom API
"""

import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import requests
import webbrowser

# Configuration
CLIENT_ID = os.getenv('DEXCOM_CLIENT_ID')
CLIENT_SECRET = os.getenv('DEXCOM_CLIENT_SECRET')
REDIRECT_URI = os.getenv('DEXCOM_REDIRECT_URI', 'http://localhost:8080/callback')
SANDBOX = os.getenv('DEXCOM_SANDBOX', 'false').lower() == 'true'

if SANDBOX:
    API_BASE = "https://sandbox-api.dexcom.com"
else:
    API_BASE = "https://api.dexcom.com"

# Global variable to store the authorization code
authorization_code = None


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP server to handle the OAuth callback"""
    
    def do_GET(self):
        global authorization_code
        
        if self.path.startswith('/callback'):
            # Parse the authorization code from the URL
            query_components = parse_qs(urlparse(self.path).query)
            
            if 'code' in query_components:
                authorization_code = query_components['code'][0]
                
                # Send success response
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                html = """
                <html>
                <head><title>Dexcom OAuth Success</title></head>
                <body style="font-family: Arial; text-align: center; padding: 50px;">
                    <h1 style="color: green;">✓ Authorization Successful!</h1>
                    <p>You have successfully authorized the Dexcom sync application.</p>
                    <p>You can close this window and return to the terminal.</p>
                </body>
                </html>
                """
                self.wfile.write(html.encode())
            elif 'error' in query_components:
                error = query_components['error'][0]
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                html = f"""
                <html>
                <head><title>Dexcom OAuth Error</title></head>
                <body style="font-family: Arial; text-align: center; padding: 50px;">
                    <h1 style="color: red;">✗ Authorization Failed</h1>
                    <p>Error: {error}</p>
                    <p>Please return to the terminal and try again.</p>
                </body>
                </html>
                """
                self.wfile.write(html.encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # Suppress logging
        pass


def exchange_code_for_token(auth_code):
    """Exchange authorization code for access token and refresh token"""
    data = {
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'code': auth_code,
        'grant_type': 'authorization_code',
        'redirect_uri': REDIRECT_URI
    }
    
    response = requests.post(
        f"{API_BASE}/v2/oauth2/token",
        data=data,
        timeout=30
    )
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error exchanging code for token: {response.status_code}")
        print(response.text)
        return None


def main():
    print("=" * 70)
    print("Dexcom to Nightscout Sync - OAuth Setup")
    print("=" * 70)
    print()
    
    # Validate configuration
    if not CLIENT_ID or not CLIENT_SECRET:
        print("❌ Error: Missing required environment variables")
        print()
        print("Please set the following environment variables:")
        print("  - DEXCOM_CLIENT_ID")
        print("  - DEXCOM_CLIENT_SECRET")
        print()
        print("You can get these by registering an application at:")
        print("https://developer.dexcom.com/")
        print()
        sys.exit(1)
    
    print(f"✓ Client ID: {CLIENT_ID}")
    print(f"✓ Redirect URI: {REDIRECT_URI}")
    print(f"✓ API Environment: {'Sandbox' if SANDBOX else 'Production'}")
    print()
    
    # Extract port from redirect URI
    port = int(urlparse(REDIRECT_URI).port or 8080)
    
    # Build authorization URL
    auth_url = (
        f"{API_BASE}/v2/oauth2/login?"
        f"client_id={CLIENT_ID}&"
        f"redirect_uri={REDIRECT_URI}&"
        f"response_type=code&"
        f"scope=offline_access"
    )
    
    print("Step 1: Authorize the application")
    print("-" * 70)
    print("Opening your web browser to authorize the application...")
    print()
    print("If the browser doesn't open automatically, visit this URL:")
    print(auth_url)
    print()
    
    # Start local HTTP server to receive callback
    server = HTTPServer(('localhost', port), OAuthCallbackHandler)
    
    # Open browser
    webbrowser.open(auth_url)
    
    print(f"✓ Local server started on port {port}")
    print("⏳ Waiting for authorization...")
    print()
    
    # Handle one request (the callback)
    server.handle_request()
    server.server_close()
    
    if not authorization_code:
        print("❌ Error: Did not receive authorization code")
        sys.exit(1)
    
    print("✓ Authorization code received")
    print()
    
    # Exchange code for tokens
    print("Step 2: Exchange authorization code for tokens")
    print("-" * 70)
    print("⏳ Requesting access token and refresh token...")
    print()
    
    token_data = exchange_code_for_token(authorization_code)
    
    if not token_data:
        print("❌ Error: Failed to get tokens")
        sys.exit(1)
    
    access_token = token_data.get('access_token')
    refresh_token = token_data.get('refresh_token')
    expires_in = token_data.get('expires_in')
    
    print("✓ Tokens received successfully!")
    print()
    
    # Display results
    print("=" * 70)
    print("Setup Complete!")
    print("=" * 70)
    print()
    print("Add this to your .env file:")
    print("-" * 70)
    print(f"DEXCOM_REFRESH_TOKEN={refresh_token}")
    print("-" * 70)
    print()
    print("Your access token will expire in:", expires_in, "seconds")
    print("The refresh token will be used to automatically get new access tokens.")
    print()
    print("Next steps:")
    print("1. Add DEXCOM_REFRESH_TOKEN to your .env file")
    print("2. Run: docker-compose up -d")
    print("3. Check logs: docker-compose logs -f")
    print()
    print("The sync service will automatically refresh tokens as needed.")
    print()


if __name__ == "__main__":
    main()
