import requests
import json
import time
from typing import Dict, List, Optional
from config import BurpConfig

class BurpAPIClient:
    def __init__(self, config: BurpConfig):
        self.config = config
        self.base_url = f"{config.api_url}/{config.api_key}/v0.1"
        self.session = requests.Session()
        
    def start_scan(self, urls: List[str], name: str = None) -> Optional[str]:
        """Start a new scan and return the task ID"""
        payload = {
            "urls": urls
        }
        # Only add name for Enterprise edition
        if name and hasattr(self, '_is_enterprise'):
            payload["name"] = name
        
        try:
            response = self.session.post(
                f"{self.base_url}/scan",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 201:
                # Extract task ID from Location header
                location = response.headers.get("Location", "")
                if location:
                    task_id = location.split("/")[-1]
                    return task_id
            
            print(f"Failed to start scan: {response.status_code} - {response.text}")
            return None
            
        except requests.RequestException as e:
            print(f"Error starting scan: {e}")
            return None
    
    def get_scan_status(self, task_id: str) -> Optional[Dict]:
        """Get scan status and results"""
        try:
            response = self.session.get(f"{self.base_url}/scan/{task_id}")
            
            if response.status_code == 200:
                return response.json()
            
            print(f"Failed to get scan status: {response.status_code}")
            return None
            
        except requests.RequestException as e:
            print(f"Error getting scan status: {e}")
            return None
    
    def wait_for_scan_completion(self, task_id: str, check_interval: int = 30) -> Optional[Dict]:
        """Wait for scan to complete and return results"""
        print(f"Waiting for scan {task_id} to complete...")
        
        while True:
            status = self.get_scan_status(task_id)
            if not status:
                return None
                
            scan_status = status.get("scan_status", "")
            
            if scan_status == "succeeded":
                print(f"Scan {task_id} completed successfully")
                return status
            elif scan_status == "failed":
                print(f"Scan {task_id} failed")
                return status
            elif scan_status in ["running", "paused"]:
                print(f"Scan {task_id} status: {scan_status}")
                time.sleep(check_interval)
            else:
                print(f"Unknown scan status: {scan_status}")
                time.sleep(check_interval)
    
    def get_issue_definitions(self) -> Optional[List[Dict]]:
        """Get available scan issue definitions"""
        try:
            response = self.session.get(f"{self.base_url}/knowledge_base/issue_definitions")
            
            if response.status_code == 200:
                return response.json()
            
            return None
            
        except requests.RequestException as e:
            print(f"Error getting issue definitions: {e}")
            return None