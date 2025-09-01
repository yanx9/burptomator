#!/usr/bin/env python3
"""
Burptomator V2 - Enhanced Burp Suite Professional Automation

Features:
- Automated Burp Suite startup with project creation
- Spider + Active scanning workflow
- HTML report generation per host
- Text file host input
- Concurrent scanning with limits
"""

import argparse
import signal
import sys
from config import Config
from scan_orchestrator import ScanOrchestrator

# Global orchestrator for cleanup
orchestrator = None

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n🛑 Interrupt received, cleaning up...")
    if orchestrator:
        orchestrator.cleanup()
    sys.exit(0)

def main():
    global orchestrator
    
    # Setup signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    parser = argparse.ArgumentParser(
        description="Burptomator V2 - Enhanced Burp Suite Automation"
    )
    
    parser.add_argument(
        "hosts_file",
        help="Path to text file containing hosts to scan (one per line)"
    )
    
    parser.add_argument(
        "--burp-path",
        default="./burpsuite_pro.jar",
        help="Path to Burp Suite Professional JAR"
    )
    
    parser.add_argument(
        "--api-jar",
        default="./burp-rest-api-2.3.2.jar",
        help="Path to burp-rest-api JAR"
    )
    
    parser.add_argument(
        "--concurrent",
        type=int,
        default=10,
        help="Maximum concurrent scans (default: 10)"
    )
    
    parser.add_argument(
        "--output-dir",
        default="./output",
        help="Base output directory for scans"
    )
    
    parser.add_argument(
        "-g", "--gui",
        action="store_true",
        help="Run Burp in GUI mode (default: headless)"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose API request logging"
    )
    
    
    args = parser.parse_args()
    
    # Create configuration
    config = Config()
    config.burp.burp_jar_path = args.burp_path
    config.burp.burp_rest_api_jar_path = args.api_jar
    config.burp.headless = not args.gui  # Inverse of GUI flag
    config.scan.hosts_file = args.hosts_file
    config.scan.max_concurrent_scans = args.concurrent
    config.project.base_output_dir = args.output_dir
    
    # Store flags globally for API clients
    import builtins
    builtins.VERBOSE_MODE = args.verbose
    
    print("🔧 Burptomator V2 Configuration:")
    print(f"   📁 Burp JAR: {config.burp.burp_jar_path}")
    print(f"   📁 REST API JAR: {config.burp.burp_rest_api_jar_path}")
    print(f"   📋 Hosts file: {config.scan.hosts_file}")
    print(f"   ⚡ Max concurrent: {config.scan.max_concurrent_scans}")
    print(f"   📄 Output dir: {config.project.base_output_dir}")
    print(f"   👤 Mode: {'GUI' if not config.burp.headless else 'Headless'}")
    print(f"   🔍 Verbose: {args.verbose}")
    print(f"   ⏸️ Unpause: enabled (default)")
    
    # Create orchestrator
    orchestrator = ScanOrchestrator(config)
    
    try:
        success = orchestrator.run_full_scan_cycle(args.hosts_file)
        
        if success:
            print("🎉 Scan cycle completed successfully!")
            sys.exit(0)
        else:
            print("❌ Scan cycle failed!")
            sys.exit(1)
    
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)
    
    finally:
        if orchestrator:
            print("🧹 Performing final cleanup...")
            orchestrator.cleanup()
            # Give cleanup some time to complete
            import time
            time.sleep(2)
            print("✅ Cleanup completed")

if __name__ == "__main__":
    main()