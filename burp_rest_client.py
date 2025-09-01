import requests
import time
from typing import Dict, List, Optional
from config import Config

class BurpRestAPIClient:
    def __init__(self, config: Config):
        self.config = config
        self.base_url = config.burp.api_url
        self.session = requests.Session()
        
        # Add API key if configured
        if config.burp.api_key:
            self.session.headers.update({"X-API-KEY": config.burp.api_key})
    
    def add_to_scope(self, target_url: str) -> bool:
        """Add URL to Burp Suite scope"""
        params = {"url": target_url}
        api_endpoint = f"{self.base_url}/burp/target/scope"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: PUT {api_endpoint}")
            print(f"🔍 API PARAMS: {params}")
        try:
            response = self.session.put(api_endpoint, params=params)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
                print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
            
            if response.status_code == 200:
                print(f"✅ Added {target_url} to scope")
                return True
            
            print(f"⚠️ Failed to add to scope: {response.status_code} - {response.text}")
            return False
            
        except requests.RequestException as e:
            print(f"❌ Error adding to scope: {e}")
            return False
        
    
    def get_burp_status(self) -> Optional[Dict]:
        """Get Burp Suite status"""
        try:
            response = self.session.get(f"{self.base_url}/burp")
            if response.status_code == 200:
                return response.json()
            return None
        except requests.RequestException as e:
            print(f"Error getting Burp status: {e}")
            return None
    
    def start_spider(self, base_url: str) -> Optional[str]:
        """Start spider scan for a URL"""
        params = {"baseUrl": base_url}
        
        try:
            response = self.session.post(
                f"{self.base_url}/burp/spider",
                params=params
            )
            
            if response.status_code == 200:
                return "spider_started"
            
            print(f"Failed to start spider: {response.status_code} - {response.text}")
            return None
            
        except requests.RequestException as e:
            print(f"Error starting spider: {e}")
            return None
    
    def start_active_scan(self, target_url: str) -> Optional[str]:
        """Start active scan for a URL"""
        params = {"baseUrl": target_url}
        api_endpoint = f"{self.base_url}/burp/scanner/scans/active"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: POST {api_endpoint}")
            print(f"🔍 API PARAMS: {params}")
        
        try:
            response = self.session.post(api_endpoint, params=params)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
                print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
            
            if response.status_code == 200:
                return "scan_started"
            
            print(f"Failed to start active scan: {response.status_code} - {response.text}")
            return None
            
        except requests.RequestException as e:
            print(f"Error starting active scan: {e}")
            return None
    
    def get_spider_status(self) -> Optional[Dict]:
        """Get spider scan status"""
        try:
            response = self.session.get(f"{self.base_url}/burp/spider/status")
            if response.status_code == 200:
                return response.json()
            return None
        except requests.RequestException as e:
            print(f"Error getting spider status: {e}")
            return None
    
    def get_scan_status(self) -> Optional[Dict]:
        """Get active scan status"""
        url = f"{self.base_url}/burp/scanner/status"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {url}")
        
        try:
            response = self.session.get(url)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE JSON: {data}")
                return data
            else:
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
            return None
        except requests.RequestException as e:
            print(f"Error getting scan status: {e}")
            return None
    
    def get_scan_status_details(self) -> Optional[Dict]:
        """Get detailed active scan status"""
        url = f"{self.base_url}/burp/scanner/status/details"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {url}")
        
        try:
            response = self.session.get(url)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE JSON: {data}")
                return data
            else:
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
            return None
        except requests.RequestException as e:
            print(f"Error getting scan status details: {e}")
            return None
    
    def wait_for_spider_completion(self, check_interval: int = 30) -> bool:
        """Wait for spider to complete"""
        print(f"⏳ Waiting for spider to complete...")
        
        while True:
            status = self.get_spider_status()
            if not status:
                return False
            
            percentage = status.get("spiderPercentage", 0)
            
            if percentage >= 100:
                print(f"✅ Spider completed (100%)")
                return True
            else:
                print(f"🕐 Spider progress: {percentage}%")
                time.sleep(check_interval)
    
    def wait_for_scan_completion(self, check_interval: int = 30) -> bool:
        """Wait for active scan to complete"""
        print(f"⏳ Waiting for active scan to complete...")
        
        while True:
            status = self.get_scan_status()
            if not status:
                return False
            
            percentage = status.get("scanPercentage", 0)
            
            if percentage >= 100:
                print(f"✅ Active scan completed (100%)")
                return True
            else:
                print(f"🕐 Active scan progress: {percentage}%")
                time.sleep(check_interval)
    
    def generate_html_report(self, target_url: str, output_path: str) -> bool:
        """Generate HTML report for a specific URL"""
        params = {
            "urlPrefix": target_url,
            "reportType": "HTML"
        }
        api_endpoint = f"{self.base_url}/burp/report"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {api_endpoint}")
            print(f"🔍 API PARAMS: {params}")
        
        try:
            response = self.session.get(api_endpoint, params=params)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
                if response.status_code != 200:
                    print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
            
            if response.status_code == 200:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print(f"✅ HTML report saved: {output_path}")
                return True
            
            print(f"❌ Failed to generate report: {response.status_code} - {response.text}")
            return False
            
        except requests.RequestException as e:
            print(f"❌ Error generating report: {e}")
            return False
    
    def get_issues(self, base_url: Optional[str] = None) -> Optional[List[Dict]]:
        """Get scan issues, optionally filtered by URL"""
        try:
            params = {}
            if base_url:
                params["urlPrefix"] = base_url
            
            response = self.session.get(f"{self.base_url}/burp/scanner/issues", params=params)
            if response.status_code == 200:
                return response.json().get("issues", [])
            return None
        except requests.RequestException as e:
            print(f"Error getting issues: {e}")
            return None
    
    def get_configuration(self) -> Optional[Dict]:
        """Get Burp configuration"""
        api_endpoint = f"{self.base_url}/burp/configuration"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: GET {api_endpoint}")
        
        try:
            response = self.session.get(api_endpoint)
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 CONFIG JSON: {data}")
                return data
            return None
        except requests.RequestException as e:
            print(f"Error getting configuration: {e}")
            return None
    
    def update_configuration(self, config_json: str) -> bool:
        """Update Burp configuration"""
        api_endpoint = f"{self.base_url}/burp/configuration"
        
        if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
            print(f"🔍 API REQUEST: PUT {api_endpoint}")
            print(f"🔍 CONFIG DATA: {config_json[:200]}...")
        
        try:
            response = self.session.put(
                api_endpoint,
                params={"configAsJson": config_json},
                json=config_json
            )
            
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                print(f"🔍 API RESPONSE: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ Configuration updated successfully")
                return True
            else:
                print(f"❌ Failed to update configuration: {response.status_code} - {response.text}")
                return False
        except requests.RequestException as e:
            print(f"Error updating configuration: {e}")
            return False