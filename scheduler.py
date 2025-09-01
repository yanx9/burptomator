import schedule
import time
import threading
from datetime import datetime
from scan_manager import ScanManager
from config import Config

class ScanScheduler:
    def __init__(self, config: Config):
        self.config = config
        self.scan_manager = ScanManager(config)
        self.running = False
        self.scheduler_thread = None
    
    def schedule_recurring_scans(self):
        """Schedule recurring scans based on configuration"""
        interval_hours = self.config.scan.scan_interval_hours
        hosts = self.config.scan.hosts
        
        print(f"Scheduling scans every {interval_hours} hours for {len(hosts)} hosts")
        
        # Schedule the scan job
        schedule.every(interval_hours).hours.do(self._run_scheduled_scan)
        
        # Also run immediately on start
        schedule.every().minute.do(self._run_initial_scan).tag('initial')
    
    def _run_initial_scan(self):
        """Run initial scan and remove the initial job"""
        print("Running initial scan...")
        self._run_scheduled_scan()
        schedule.clear('initial')
        return schedule.CancelJob
    
    def _run_scheduled_scan(self):
        """Execute scheduled scan for all hosts"""
        print(f"Starting scheduled scan at {datetime.now()}")
        
        try:
            results = self.scan_manager.start_concurrent_scans(self.config.scan.hosts)
            
            print(f"Scheduled scan batch completed:")
            for result in results:
                if "error" in result:
                    print(f"  - Error: {result['error']}")
                else:
                    print(f"  - {result['host']}: {result['name']}")
        
        except Exception as e:
            print(f"Error during scheduled scan: {e}")
    
    def start(self):
        """Start the scheduler"""
        if self.running:
            print("Scheduler is already running")
            return
        
        self.schedule_recurring_scans()
        self.running = True
        
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        print("Scheduler started")
    
    def _run_scheduler(self):
        """Run the scheduler loop"""
        while self.running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        schedule.clear()
        print("Scheduler stopped")
    
    def get_status(self) -> dict:
        """Get scheduler status"""
        return {
            "running": self.running,
            "scheduled_jobs": len(schedule.jobs),
            "next_run": str(schedule.next_run()) if schedule.jobs else "No jobs scheduled"
        }