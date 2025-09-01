import os
from datetime import datetime
from typing import List
import time
import random
from config import Config
from burp_process_manager import BurpProcessManager
from burp_rest_client import BurpRestAPIClient
from burp_official_api_client import BurpOfficialAPIClient
from scope_manager import ScopeManager

class ScanOrchestrator:
    def __init__(self, config: Config):
        self.config = config
        self.process_manager = BurpProcessManager(config)
        self.vmware_api_client = BurpRestAPIClient(config)  # For reports only
        self.official_api_client = BurpOfficialAPIClient(config)  # For scans
        self.scope_manager = ScopeManager(config)  # For scope management
        
        # Create base output directory
        os.makedirs(config.project.base_output_dir, exist_ok=True)
    
    def load_hosts_from_file(self, hosts_file: str) -> List[str]:
        """Load hosts from text file"""
        if not os.path.exists(hosts_file):
            print(f"❌ Hosts file not found: {hosts_file}")
            return []
        
        hosts = []
        with open(hosts_file, 'r') as f:
            for line in f:
                host = line.strip()
                if host and not host.startswith('#'):
                    # Ensure proper URL format
                    if not host.startswith(('http://', 'https://')):
                        host = f"https://{host}"
                    hosts.append(host)
        
        print(f"📋 Loaded {len(hosts)} hosts from {hosts_file}")
        return hosts
    
    def configure_scanner_auto_start(self):
        """Configure Burp Scanner to automatically start scans (unpause by default)"""
        try:
            # Get current configuration
            config = self.vmware_api_client.get_configuration()
            if not config:
                print("⚠️ Could not get current configuration")
                return
            
            # Look for scanner configuration and modify it to auto-start
            # This is a best-effort attempt - Burp config structure can be complex
            scanner_config = {
                "scanner": {
                    "auditing_engine": {
                        "pause_scan": False,
                        "auto_start_audit": True
                    }
                }
            }
            
            # Try to update the configuration
            import json
            config_json = json.dumps(scanner_config)
            
            if self.vmware_api_client.update_configuration(config_json):
                print("✅ Scanner configured for auto-start")
            else:
                print("⚠️ Could not update scanner configuration - scans may need manual resume")
                print("💬 If scans are paused, you may need to resume them manually in the GUI")
                
        except Exception as e:
            print(f"⚠️ Scanner configuration failed: {e}")
            print("💬 If scans are paused, you may need to resume them manually in the GUI")
    
    def generate_host_report(self, host: str) -> bool:
        """Generate HTML report for a specific host"""
        scan_folder = self.process_manager.get_scan_folder()
        if not scan_folder:
            print("❌ No scan folder available")
            return False
        
        reports_dir = self.config.project.generate_reports_dir(scan_folder)
        os.makedirs(reports_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        host_clean = host.replace("https://", "").replace("http://", "").replace("/", "_").replace(":", "_")
        
        report_filename = f"{host_clean}_{timestamp}_report.html"
        report_path = os.path.join(reports_dir, report_filename)
        
        print(f"📄 Generating report for {host}...")
        return self.vmware_api_client.generate_html_report(host, report_path)
    
    def run_official_api_scans(self, hosts: List[str]) -> List[bool]:
        """Run scans using the official Burp API at port 1337"""
        print(f"🚀 Starting scans using official Burp API for {len(hosts)} hosts")
        print(f"⚡ Max concurrent scans: {self.config.scan.max_concurrent_scans}")
        
        results = []
        scan_queue = hosts.copy()
        active_scans = {}  # scan_id -> host
        next_scan_id = 3  # Scans start from ID 3
        completed_hosts = []
        
        # Start initial scans (up to max concurrent)
        print("🏁 Starting initial scans...")
        while len(active_scans) < self.config.scan.max_concurrent_scans and scan_queue:
            host = scan_queue.pop(0)
            print(f"🕷️ Starting crawl and scan for: {host}")
            
            # Add small delay between scan starts
            if active_scans:
                delay = 1 + random.uniform(0, 1)
                print(f"🕐 Waiting {delay:.1f}s before next scan...")
                time.sleep(delay)
            
            scan_result = self.official_api_client.start_scan(host)
            if scan_result:
                scan_id = next_scan_id
                active_scans[scan_id] = host
                next_scan_id += 1
                print(f"✅ Scan started for {host} (ID: {scan_id})")
            else:
                print(f"❌ Failed to start scan for {host}")
                results.append(False)
                completed_hosts.append(host)
        
        # Monitor scan progress
        print(f"⏳ Monitoring {len(active_scans)} active scans...")
        while active_scans:
            time.sleep(30)  # Check every 30 seconds
            
            completed_scan_ids = []
            
            # Check each active scan
            for scan_id, host in active_scans.items():
                scan_status = self.official_api_client.get_scan_status(str(scan_id))
                if scan_status:
                    status = scan_status.get("scan_status", "unknown")
                    issue_events = scan_status.get("issue_events", [])
                    issue_count = len(issue_events) if issue_events else 0
                    
                    if status == "succeeded":
                        print(f"✅ Scan {scan_id} completed for {host} - found {issue_count} issues")
                        
                        # Generate report
                        report_success = self.generate_host_report(host)
                        results.append(report_success)
                        completed_hosts.append(host)
                        completed_scan_ids.append(scan_id)
                        
                        # Start next scan from queue if available
                        if scan_queue:
                            next_host = scan_queue.pop(0)
                            print(f"🏁 Starting next scan for: {next_host}")
                            
                            delay = 1 + random.uniform(0, 1)
                            print(f"🕐 Waiting {delay:.1f}s before starting scan...")
                            time.sleep(delay)
                            
                            scan_result = self.official_api_client.start_scan(next_host)
                            if scan_result:
                                new_scan_id = next_scan_id
                                active_scans[new_scan_id] = next_host
                                next_scan_id += 1
                                print(f"✅ Scan started for {next_host} (ID: {new_scan_id})")
                            else:
                                print(f"❌ Failed to start scan for {next_host}")
                                results.append(False)
                                completed_hosts.append(next_host)
                    
                    elif status in ["failed", "cancelled"]:
                        print(f"❌ Scan {scan_id} failed for {host} (status: {status})")
                        results.append(False)
                        completed_hosts.append(host)
                        completed_scan_ids.append(scan_id)
                        
                        # Start next scan from queue if available
                        if scan_queue:
                            next_host = scan_queue.pop(0)
                            print(f"🏁 Starting next scan for: {next_host}")
                            
                            delay = 1 + random.uniform(0, 1)
                            print(f"🕐 Waiting {delay:.1f}s before starting scan...")
                            time.sleep(delay)
                            
                            scan_result = self.official_api_client.start_scan(next_host)
                            if scan_result:
                                new_scan_id = next_scan_id
                                active_scans[new_scan_id] = next_host
                                next_scan_id += 1
                                print(f"✅ Scan started for {next_host} (ID: {new_scan_id})")
                            else:
                                print(f"❌ Failed to start scan for {next_host}")
                                results.append(False)
                                completed_hosts.append(next_host)
                    
                    else:
                        print(f"🔄 Scan {scan_id} ({host}): {status} - {issue_count} issues found so far")
            
            # Remove completed scans from active tracking
            for scan_id in completed_scan_ids:
                del active_scans[scan_id]
            
            if active_scans:
                print(f"📊 Active scans: {len(active_scans)}, Queue: {len(scan_queue)}")
        
        print(f"✅ All scans completed!")
        
        # Final status report
        successful = sum(results)
        total = len(hosts)
        print(f"📊 Final results: {successful}/{total} successful")
        
        return results
    
    def run_full_scan_cycle(self, hosts_file: str) -> bool:
        """Run complete scan cycle: start Burp, scan hosts, generate reports"""
        print("🎬 Starting Burptomator scan cycle...")
        
        try:
            # Start Burp Suite with REST API
            print("🚀 Step 1: Starting Burp Suite with REST API...")
            if not self.process_manager.start_burp_with_rest_api():
                print("❌ Failed to start Burp Suite")
                return False
            
            print(f"📁 Project file: {self.process_manager.get_project_file()}")
            
            # Configure scanner to auto-start scans (default behavior)
            print("⚙️ Configuring scanner settings to unpause...")
            self.configure_scanner_auto_start()
            
            # Load hosts
            print("📋 Step 2: Loading hosts from file...")
            hosts = self.load_hosts_from_file(hosts_file)
            if not hosts:
                print("❌ No hosts to scan")
                return False
            
            print(f"✅ Loaded {len(hosts)} hosts: {', '.join(hosts)}")
            
            # Setup scope
            print("🎯 Step 3: Setting up scan scope...")
            if not self.scope_manager.setup_scope_for_scan(hosts):
                print("⚠️ Failed to setup scope, continuing with scan anyway...")
            else:
                print("✅ Scan scope configured successfully")
                
                # Add common exclusions to reduce noise
                print("🚫 Adding common file exclusions...")
                self.scope_manager.add_common_exclusions()
            
            # Run scans
            print("🎯 Step 4: Starting scans...")
            results = self.run_official_api_scans(hosts)
            
            # Summary
            successful = sum(results)
            total = len(results)
            print(f"\n📊 Scan Summary:")
            print(f"   ✅ Successful: {successful}/{total}")
            print(f"   ❌ Failed: {total - successful}/{total}")
            print(f"   📁 Project: {self.process_manager.get_project_file()}")
            scan_folder = self.process_manager.get_scan_folder()
            if scan_folder:
                reports_dir = self.config.project.generate_reports_dir(scan_folder)
                print(f"   📄 Reports: {reports_dir}")
            
            return successful > 0
            
        except Exception as e:
            print(f"❌ Scan cycle failed: {e}")
            return False
        
        finally:
            # Always stop Burp Suite
            self.process_manager.stop_burp()
    
    def cleanup(self):
        """Cleanup resources"""
        self.process_manager.stop_burp()