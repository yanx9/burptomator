import requests
import time
from typing import Dict, List, Optional
from config import Config

class BurpOfficialAPIClient:
    def __init__(self, config: Config):
        self.config = config
        self.base_url = config.burp.official_api_url
        self.session = requests.Session()
        
        # Add API key if configured
        if config.burp.api_key:
            self.session.headers.update({"X-API-KEY": config.burp.api_key})
    
    def add_to_scope(self, target_url: str) -> bool:
        """Add URL to Burp Suite scope using official API"""
        api_endpoint = f"{self.base_url}/scan/scope"
        payload = {
            "type": "NamedInsertionPoint",
            "name": "URL",
            "base_value": target_url
        }
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: POST {api_endpoint}")
            print(f"🔍 API PAYLOAD: {payload}")
        
        try:
            response = self.session.post(api_endpoint, json=payload)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
                if response.status_code != 200:
                    print(f"🔍 API RESPONSE TEXT: {response.text}")
            
            if response.status_code in [200, 201]:
                print(f"✅ Added {target_url} to scope")
                return True
            
            print(f"⚠️ Failed to add to scope: {response.status_code} - {response.text}")
            return False
            
        except requests.RequestException as e:
            print(f"❌ Error adding to scope: {e}")
            return False
    
    def start_scan(self, target_url: str) -> Optional[str]:
        """Start crawl and scan for a URL using official API"""
        api_endpoint = f"{self.base_url}/scan"
        payload = {"urls": [target_url]}
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: POST {api_endpoint}")
            print(f"🔍 API PAYLOAD: {payload}")
        
        try:
            response = self.session.post(api_endpoint, json=payload)
            
            # Always show response details when there's an error or in verbose mode
            show_details = (response.status_code not in [200, 201]) or (hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False))
            
            if show_details:
                print(f"🔍 API RESPONSE: {response.status_code}")
                print(f"🔍 API RESPONSE HEADERS: {dict(response.headers)}")
                print(f"🔍 API RESPONSE TEXT: '{response.text}'")
                print(f"🔍 API RESPONSE LENGTH: {len(response.text)} characters")
            
            if response.status_code in [200, 201]:
                if response.text.strip():
                    scan_data = response.json()
                    scan_id = scan_data.get("id")
                    print(f"✅ Scan started for {target_url}, ID: {scan_id}")
                    return scan_id
                else:
                    print(f"✅ Scan started for {target_url} (empty response, no ID)")
                    return "started_no_id"
            
            print(f"❌ Failed to start scan: {response.status_code} - {response.text}")
            return None
            
        except requests.RequestException as e:
            print(f"❌ Network error starting scan: {e}")
            return None
        except Exception as e:
            print(f"❌ Error parsing scan response: {e}")
            print(f"🔍 Raw response: '{response.text if 'response' in locals() else 'No response'}'")
            return None
    
    def get_scan_status(self, scan_id: str) -> Optional[Dict]:
        """Get scan status using official API"""
        api_endpoint = f"{self.base_url}/scan/{scan_id}"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {api_endpoint}")
        
        try:
            response = self.session.get(api_endpoint)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE JSON: {data}")
                return data
            return None
        except requests.RequestException as e:
            print(f"Error getting scan status: {e}")
            return None
    
    def get_all_scans(self) -> Optional[List[Dict]]:
        """Get all scans using official API"""
        api_endpoint = f"{self.base_url}/scan"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {api_endpoint}")
        
        try:
            response = self.session.get(api_endpoint)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE JSON: {data}")
                return data.get("scans", [])
            return None
        except requests.RequestException as e:
            print(f"Error getting all scans: {e}")
            return None
    
    def wait_for_scan_completion(self, scan_id: str, check_interval: int = 30) -> bool:
        """Wait for scan to complete using official API"""
        print(f"⏳ Waiting for scan {scan_id} to complete...")
        
        while True:
            status = self.get_scan_status(scan_id)
            if not status:
                return False
            
            scan_status = status.get("scan_status", "unknown")
            
            if scan_status in ["succeeded", "failed", "cancelled"]:
                if scan_status == "succeeded":
                    print(f"✅ Scan {scan_id} completed successfully")
                    return True
                else:
                    print(f"❌ Scan {scan_id} ended with status: {scan_status}")
                    return False
            else:
                print(f"🔄 Scan {scan_id} status: {scan_status}")
                time.sleep(check_interval)