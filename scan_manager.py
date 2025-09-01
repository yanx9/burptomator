import asyncio
import threading
from datetime import datetime
from typing import Dict, List
from concurrent.futures import ThreadPoolExecutor
from burp_client import BurpAPIClient
from config import Config
import os
import json

class ScanManager:
    def __init__(self, config: Config):
        self.config = config
        self.client = BurpAPIClient(config.burp)
        self.active_scans: Dict[str, Dict] = {}
        self.completed_scans: List[Dict] = []
        
        # Create output directory if it doesn't exist
        os.makedirs(config.scan.output_dir, exist_ok=True)
    
    def start_single_scan(self, host: str) -> Dict:
        """Start a scan for a single host"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        scan_name = f"{self.config.scan.scan_name_prefix}_{host}_{timestamp}"
        
        print(f"Starting scan for {host} - {scan_name}")
        
        task_id = self.client.start_scan([host], scan_name)
        
        if task_id:
            scan_info = {
                "task_id": task_id,
                "host": host,
                "name": scan_name,
                "start_time": datetime.now().isoformat(),
                "status": "started"
            }
            self.active_scans[task_id] = scan_info
            return scan_info
        
        return {"error": f"Failed to start scan for {host}"}
    
    def monitor_scan(self, task_id: str) -> Dict:
        """Monitor a scan until completion and save results"""
        if task_id not in self.active_scans:
            return {"error": "Scan not found"}
        
        scan_info = self.active_scans[task_id]
        
        # Wait for scan completion
        result = self.client.wait_for_scan_completion(task_id)
        
        if result:
            scan_info["end_time"] = datetime.now().isoformat()
            scan_info["status"] = result.get("scan_status", "unknown")
            scan_info["result"] = result
            
            # Save scan results
            self._save_scan_results(scan_info)
            
            # Move to completed scans
            self.completed_scans.append(scan_info)
            del self.active_scans[task_id]
            
            return scan_info
        
        return {"error": f"Failed to complete scan {task_id}"}
    
    def start_concurrent_scans(self, hosts: List[str]) -> List[Dict]:
        """Start scans for multiple hosts with concurrency control"""
        results = []
        
        with ThreadPoolExecutor(max_workers=self.config.scan.max_concurrent_scans) as executor:
            # Start all scans
            scan_futures = []
            for host in hosts:
                scan_info = self.start_single_scan(host)
                if "task_id" in scan_info:
                    future = executor.submit(self.monitor_scan, scan_info["task_id"])
                    scan_futures.append(future)
                    results.append(scan_info)
            
            # Wait for all scans to complete
            for future in scan_futures:
                try:
                    completed_scan = future.result()
                    print(f"Completed scan: {completed_scan.get('name', 'unknown')}")
                except Exception as e:
                    print(f"Scan failed with exception: {e}")
        
        return results
    
    def _save_scan_results(self, scan_info: Dict):
        """Save scan results to files"""
        timestamp = scan_info.get("start_time", "unknown").replace(":", "-")
        host = scan_info.get("host", "unknown").replace("https://", "").replace("http://", "").replace("/", "_")
        
        # Save JSON report
        json_filename = f"{host}_{timestamp}_report.json"
        json_path = os.path.join(self.config.scan.output_dir, json_filename)
        
        with open(json_path, 'w') as f:
            json.dump(scan_info, f, indent=2)
        
        print(f"Saved scan report: {json_path}")
        
        # TODO: HTML report generation will be implemented later
        # TODO: .burp file saving will be implemented later
    
    def get_scan_summary(self) -> Dict:
        """Get summary of all scans"""
        return {
            "active_scans": len(self.active_scans),
            "completed_scans": len(self.completed_scans),
            "total_scans": len(self.active_scans) + len(self.completed_scans)
        }