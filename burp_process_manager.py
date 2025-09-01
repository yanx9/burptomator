import subprocess
import time
import requests
import os
import json
import tempfile
from typing import Optional
from config import Config

class BurpProcessManager:
    def __init__(self, config: Config):
        self.config = config
        self.process: Optional[subprocess.Popen] = None
        self.project_file: Optional[str] = None
        self.scan_folder: Optional[str] = None
    
    def create_project_file(self, scan_folder: str) -> str:
        """Create a new Burp project file in the scan folder"""
        project_path = self.config.project.generate_project_path(scan_folder)
        os.makedirs(os.path.dirname(project_path), exist_ok=True)
        
        self.project_file = project_path
        return project_path
    
    def start_burp_with_rest_api(self) -> bool:
        """Start Burp Suite with burp-rest-api extension"""
        if not os.path.exists(self.config.burp.burp_jar_path):
            print(f"❌ Burp Suite JAR not found: {self.config.burp.burp_jar_path}")
            return False
        
        if not os.path.exists(self.config.burp.burp_rest_api_jar_path):
            print(f"❌ burp-rest-api JAR not found: {self.config.burp.burp_rest_api_jar_path}")
            return False
        
        # Generate scan folder name
        scan_folder = self.config.project.generate_scan_folder()
        project_file = self.create_project_file(scan_folder)
        
        # Store scan folder for later use
        self.scan_folder = scan_folder
        
        # Use shell=True and proper quoting for Windows PowerShell compatibility
        classpath = "burpsuite_pro.jar;burp-rest-api-2.3.2.jar"
        cmd_str = f'java --add-opens=java.desktop/javax.swing=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -cp "{classpath}" org.springframework.boot.loader.launch.JarLauncher --project-file="{project_file}" --server.port={self.config.burp.api_port} --server.address=127.0.0.1 --disable-auto-update --use-defaults'
        
        if self.config.burp.headless:
            cmd_str += " --headless.mode=true"
        else:
            cmd_str += " --headless.mode=false"
        
        # Add user config and unpause flags
        cmd_str += " --user-config-file=user.json --unpause-spider-and-scanner"
        
        print(f"🚀 Starting Burp Suite with project: {project_file}")
        print(f"📡 REST API will be available at: {self.config.burp.api_url}")
        
        try:
            print(f"🔧 Running command: {cmd_str}")
            
            # Redirect stdout/stderr to hide server logs unless verbose
            if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                self.process = subprocess.Popen(cmd_str, shell=True)
            else:
                # Hide server output by redirecting to DEVNULL
                self.process = subprocess.Popen(
                    cmd_str,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    shell=True
                )
            
            # Give it a moment to start
            import time
            time.sleep(5)
            
            # Check if process is still running
            if self.process.poll() is not None:
                print(f"❌ Process exited early!")
                return False
            
            print("✅ Process is still running")
            print(f"   PID: {self.process.pid}")
            print(f"   Return code: {self.process.returncode}")
            
            # Wait for API to be ready
            return self.wait_for_api_ready()
            
        except Exception as e:
            print(f"❌ Failed to start Burp Suite: {e}")
            return False
    
    def wait_for_api_ready(self, timeout: int = 120) -> bool:
        """Wait for the REST API to become available"""
        print("⏳ Waiting for REST API to start...")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # First check if process is still alive
            if self.process and self.process.poll() is not None:
                print("❌ Burp process died while waiting for API")
                return False
            
            try:
                # Test the versions endpoint - should return 200 when fully ready
                api_endpoint = f"{self.config.burp.api_url}/burp/versions"
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API REQUEST: GET {api_endpoint}")
                
                response = requests.get(api_endpoint, timeout=5)
                
                if hasattr(__builtins__, 'VERBOSE_MODE') and getattr(__builtins__, 'VERBOSE_MODE', False):
                    print(f"🔍 API RESPONSE: {response.status_code}")
                    if response.status_code != 200:
                        print(f"🔍 API RESPONSE TEXT: {response.text[:200]}..." if len(response.text) > 200 else f"🔍 API RESPONSE TEXT: {response.text}")
                
                if response.status_code == 200:
                    print("✅ REST API is fully ready! (versions endpoint accessible)")
                    # Wait a few extra seconds to be absolutely sure
                    print("⏳ Waiting 5 more seconds for full initialization...")
                    time.sleep(5)
                    return True
                        
            except requests.RequestException:
                elapsed = int(time.time() - start_time)
                if elapsed % 15 == 0:  # Print every 15 seconds
                    print(f"⏳ [{elapsed}s] Waiting for API to be fully ready...")
            
            time.sleep(3)
        
        print("❌ Timeout waiting for REST API")
        return False
    
    def stop_burp(self):
        """Stop Burp Suite process"""
        if self.process:
            print("🛑 Stopping Burp Suite...")
            
            # Check if process is still alive
            if self.process.poll() is None:
                print(f"🔄 Process PID {self.process.pid} is still running, attempting graceful shutdown...")
                
                # Try graceful termination first
                self.process.terminate()
                
                # Wait for graceful shutdown
                try:
                    self.process.wait(timeout=15)
                    print("✅ Burp Suite terminated gracefully")
                except subprocess.TimeoutExpired:
                    print("⚠️ Graceful shutdown timeout, force killing Burp Suite...")
                    self.process.kill()
                    try:
                        self.process.wait(timeout=5)
                        print("✅ Burp Suite force killed")
                    except subprocess.TimeoutExpired:
                        print("❌ Failed to kill Burp Suite process - it may still be running")
                        
                        # On Windows, try to kill the process tree
                        try:
                            import os
                            if os.name == 'nt':  # Windows
                                import subprocess
                                subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.process.pid)], 
                                             capture_output=True, check=False)
                                print("✅ Used taskkill to terminate process tree")
                        except Exception as e:
                            print(f"⚠️ Failed to use taskkill: {e}")
            else:
                print("✅ Burp Suite process already terminated")
            
            self.process = None
            print("✅ Burp Suite cleanup completed")
    
    def is_running(self) -> bool:
        """Check if Burp Suite process is running"""
        return self.process is not None and self.process.poll() is None
    
    def get_project_file(self) -> Optional[str]:
        """Get the current project file path"""
        return self.project_file
    
    def get_scan_folder(self) -> Optional[str]:
        """Get the current scan folder name"""
        return self.scan_folder
    
