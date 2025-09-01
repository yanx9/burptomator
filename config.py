from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

class BurpConfig(BaseModel):
    burp_jar_path: str = "./burpsuite_pro_v2025.7.4.jar"
    burp_rest_api_jar_path: str = "./burp-rest-api-2.3.2.jar"
    api_url: str = "http://127.0.0.1:8090"  # VMware API for reports only
    official_api_url: str = "http://127.0.0.1:1337/v0.1"  # Official Burp API for scans
    api_key: Optional[str] = os.getenv("BURP_API_KEY")
    headless: bool = True
    proxy_port: int = 8080
    api_port: int = 8090

class ProjectConfig(BaseModel):
    base_output_dir: str = "./output"
    
    def generate_scan_folder(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"scan_{timestamp}"
    
    def generate_project_path(self, scan_folder: str) -> str:
        return os.path.join(self.base_output_dir, scan_folder, "project.burp")
    
    def generate_reports_dir(self, scan_folder: str) -> str:
        return os.path.join(self.base_output_dir, scan_folder, "reports")

class ScanConfig(BaseModel):
    hosts_file: str = "hosts.txt"
    max_concurrent_scans: int = 10
    scan_interval_hours: int = 24
    report_format: str = "HTML"  # HTML, XML, etc.

class Config(BaseModel):
    burp: BurpConfig = BurpConfig()
    project: ProjectConfig = ProjectConfig()
    scan: ScanConfig = ScanConfig()