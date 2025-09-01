#!/usr/bin/env python3
"""
Test script to verify Burp Suite startup with burp-rest-api
"""

import subprocess
import time
import requests
import os

def test_burp_startup():
    burp_jar = "E:/Pliki programow/BurpSuitePro/burpsuite_pro.jar"
    api_jar = "E:/Pliki programow/BurpSuitePro/burp-rest-api-2.3.2.jar"
    
    print("🧪 Testing Burp Suite startup...")
    
    # Check files exist
    if not os.path.exists(burp_jar):
        print(f"❌ Burp JAR not found: {burp_jar}")
        return False
    
    if not os.path.exists(api_jar):
        print(f"❌ API JAR not found: {api_jar}")
        return False
    
    print("✅ Both JAR files found")
    
    # Build command
    cmd = [
        "java",
        "--add-opens=java.desktop/javax.swing=ALL-UNNAMED",
        "--add-opens=java.base/java.lang=ALL-UNNAMED",
        "-cp",
        f"{burp_jar};{api_jar}",
        "org.springframework.boot.loader.launch.JarLauncher",
        "--headless",
        "--server.port", "8090",
        "--server.address", "127.0.0.1"
    ]
    
    print(f"🔧 Command: {' '.join(cmd)}")
    
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        print("⏳ Starting Burp Suite...")
        time.sleep(10)  # Wait longer for startup
        
        # Check if process is running
        if process.poll() is not None:
            stdout, stderr = process.communicate()
            print(f"❌ Process exited!")
            print(f"STDOUT:\n{stdout}")
            print(f"STDERR:\n{stderr}")
            return False
        
        print("✅ Process is running, checking output...")
        
        # Read some output to see what's happening
        time.sleep(5)  # Wait a bit more
        
        # Try to read current output (non-blocking)
        import select
        import sys
        
        if hasattr(select, 'select'):  # Unix-like systems
            ready, _, _ = select.select([process.stdout], [], [], 0.1)
            if ready:
                output = process.stdout.read(1024)
                print(f"📝 Process output: {output}")
        else:  # Windows - try different approach
            # Check if there's output available
            try:
                # On Windows, we need to be careful about blocking
                print("📝 Process seems to be running, let's check the API...")
            except:
                pass
        
        print("🔍 Testing API endpoints...")
        
        # Test API endpoints
        api_base = "http://127.0.0.1:8090"
        
        # Try different endpoints
        endpoints_to_test = [
            "/",
            "/actuator/health",
            "/swagger-ui/index.html",
            "/burp"
        ]
        
        for endpoint in endpoints_to_test:
            try:
                response = requests.get(f"{api_base}{endpoint}", timeout=5)
                print(f"✅ {endpoint}: {response.status_code}")
                if response.status_code == 200:
                    print(f"   Response length: {len(response.text)}")
            except requests.RequestException as e:
                print(f"❌ {endpoint}: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        if 'process' in locals():
            print("🛑 Stopping process...")
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

if __name__ == "__main__":
    test_burp_startup()