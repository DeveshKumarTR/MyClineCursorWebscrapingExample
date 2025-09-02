import schedule
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Callable, Dict, Any, Optional
import json
import os
from webscraper import CursorBasedScraper, ScrapingConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WebScrapingScheduler:
    """Scheduler for web scraping tasks with 8:00 AM daily execution"""
    
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.scraper = None
        self.is_running = False
        self.scheduler_thread = None
        self.current_job = None
        self.last_run_stats = {}
        self.stop_event = threading.Event()
        
    def _create_scraper(self) -> CursorBasedScraper:
        """Create a new scraper instance"""
        return CursorBasedScraper(self.config)
    
    def _run_scraping_job(self):
        """Execute the scraping job with boundary conditions"""
        job_start_time = datetime.now()
        logger.info(f"Starting scheduled scraping job at {job_start_time}")
        
        try:
            # Create new scraper instance for this job
            self.scraper = self._create_scraper()
            
            # Check if it's within the allowed time window (8:00 AM - 12:00 PM)
            current_hour = job_start_time.hour
            if not (8 <= current_hour < 12):
                logger.warning(f"Job started outside allowed time window (8:00-12:00). Current hour: {current_hour}")
                # Still allow execution but log the warning
            
            # Start scraping
            scraped_data = self.scraper.scrape_with_cursor()
            
            # Save data with timestamp
            timestamp = job_start_time.strftime("%Y%m%d_%H%M%S")
            filename = f"scheduled_scrape_{timestamp}.json"
            saved_file = self.scraper.save_data(filename)
            
            # Get final stats
            stats = self.scraper.get_stats()
            stats['job_start_time'] = job_start_time.isoformat()
            stats['job_end_time'] = datetime.now().isoformat()
            stats['saved_file'] = saved_file
            stats['total_records'] = len(scraped_data)
            
            self.last_run_stats = stats
            
            # Save stats to separate file
            stats_filename = f"scraping_stats_{timestamp}.json"
            with open(stats_filename, 'w') as f:
                json.dump(stats, f, indent=2)
            
            logger.info(f"Scheduled scraping job completed successfully")
            logger.info(f"Stats: {json.dumps(stats, indent=2)}")
            
        except Exception as e:
            logger.error(f"Error in scheduled scraping job: {e}")
            self.last_run_stats = {
                'error': str(e),
                'job_start_time': job_start_time.isoformat(),
                'job_end_time': datetime.now().isoformat(),
                'success': False
            }
        finally:
            # Clean up
            if self.scraper:
                self.scraper.stop_scraping()
                self.scraper = None
    
    def _scheduler_worker(self):
        """Worker thread for the scheduler"""
        logger.info("Scheduler worker thread started")
        
        while not self.stop_event.is_set():
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in scheduler worker: {e}")
                time.sleep(60)
        
        logger.info("Scheduler worker thread stopped")
    
    def start_scheduler(self):
        """Start the daily scheduler for 8:00 AM"""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        # Clear any existing jobs
        schedule.clear()
        
        # Schedule daily job at 8:00 AM
        self.current_job = schedule.every().day.at("08:00").do(self._run_scraping_job)
        
        logger.info("Scheduled daily web scraping at 8:00 AM")
        logger.info(f"Next run: {schedule.next_run()}")
        
        # Start scheduler thread
        self.is_running = True
        self.stop_event.clear()
        self.scheduler_thread = threading.Thread(target=self._scheduler_worker, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Scheduler started successfully")
    
    def stop_scheduler(self):
        """Stop the scheduler"""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return
        
        logger.info("Stopping scheduler...")
        
        # Stop the scheduler thread
        self.stop_event.set()
        
        # Stop current scraping job if running
        if self.scraper and self.scraper.is_running:
            logger.info("Stopping current scraping job...")
            self.scraper.stop_scraping()
        
        # Wait for thread to finish
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=10)
        
        # Clear scheduled jobs
        schedule.clear()
        
        self.is_running = False
        self.current_job = None
        
        logger.info("Scheduler stopped successfully")
    
    def run_job_now(self):
        """Run the scraping job immediately (for testing)"""
        logger.info("Running scraping job immediately...")
        
        # Run in separate thread to avoid blocking
        job_thread = threading.Thread(target=self._run_scraping_job, daemon=True)
        job_thread.start()
        
        return job_thread
    
    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get current scheduler status"""
        status = {
            'is_running': self.is_running,
            'current_time': datetime.now().isoformat(),
            'last_run_stats': self.last_run_stats,
            'scraper_running': self.scraper.is_running if self.scraper else False
        }
        
        if self.is_running and self.current_job:
            try:
                status['next_run'] = schedule.next_run().isoformat()
                status['jobs_count'] = len(schedule.jobs)
            except:
                status['next_run'] = None
                status['jobs_count'] = 0
        
        return status
    
    def get_time_until_next_run(self) -> Optional[timedelta]:
        """Get time until next scheduled run"""
        if not self.is_running or not self.current_job:
            return None
        
        try:
            next_run = schedule.next_run()
            return next_run - datetime.now()
        except:
            return None

class ScrapingJobManager:
    """Manager for multiple scraping jobs with different schedules"""
    
    def __init__(self):
        self.schedulers = {}
        self.is_running = False
        
    def add_job(self, job_name: str, config: ScrapingConfig) -> WebScrapingScheduler:
        """Add a new scraping job"""
        if job_name in self.schedulers:
            logger.warning(f"Job {job_name} already exists. Replacing...")
            self.remove_job(job_name)
        
        scheduler = WebScrapingScheduler(config)
        self.schedulers[job_name] = scheduler
        
        logger.info(f"Added scraping job: {job_name}")
        return scheduler
    
    def remove_job(self, job_name: str):
        """Remove a scraping job"""
        if job_name in self.schedulers:
            scheduler = self.schedulers[job_name]
            scheduler.stop_scheduler()
            del self.schedulers[job_name]
            logger.info(f"Removed scraping job: {job_name}")
        else:
            logger.warning(f"Job {job_name} not found")
    
    def start_all_jobs(self):
        """Start all scheduled jobs"""
        logger.info("Starting all scraping jobs...")
        
        for job_name, scheduler in self.schedulers.items():
            try:
                scheduler.start_scheduler()
                logger.info(f"Started job: {job_name}")
            except Exception as e:
                logger.error(f"Failed to start job {job_name}: {e}")
        
        self.is_running = True
        logger.info("All jobs started")
    
    def stop_all_jobs(self):
        """Stop all scheduled jobs"""
        logger.info("Stopping all scraping jobs...")
        
        for job_name, scheduler in self.schedulers.items():
            try:
                scheduler.stop_scheduler()
                logger.info(f"Stopped job: {job_name}")
            except Exception as e:
                logger.error(f"Failed to stop job {job_name}: {e}")
        
        self.is_running = False
        logger.info("All jobs stopped")
    
    def get_all_status(self) -> Dict[str, Any]:
        """Get status of all jobs"""
        status = {
            'manager_running': self.is_running,
            'total_jobs': len(self.schedulers),
            'jobs': {}
        }
        
        for job_name, scheduler in self.schedulers.items():
            status['jobs'][job_name] = scheduler.get_scheduler_status()
        
        return status

# Example usage and testing
if __name__ == "__main__":
    # Example configuration
    config = ScrapingConfig(
        base_url="https://jsonplaceholder.typicode.com/posts",
        max_pages=5,
        delay_between_requests=1.0,
        timeout=30
    )
    
    # Create and start scheduler
    scheduler = WebScrapingScheduler(config)
    
    try:
        # Start the scheduler
        scheduler.start_scheduler()
        
        # Print status
        status = scheduler.get_scheduler_status()
        print(f"Scheduler Status: {json.dumps(status, indent=2)}")
        
        # For testing, you can run job immediately
        print("\nRunning job immediately for testing...")
        job_thread = scheduler.run_job_now()
        
        # Wait for job to complete (for testing)
        job_thread.join()
        
        # Print final status
        final_status = scheduler.get_scheduler_status()
        print(f"\nFinal Status: {json.dumps(final_status, indent=2)}")
        
        # Keep scheduler running (comment out for testing)
        # print("\nScheduler is running. Press Ctrl+C to stop...")
        # while True:
        #     time.sleep(60)
        #     print(f"Status: {scheduler.get_scheduler_status()}")
        
    except KeyboardInterrupt:
        print("\nStopping scheduler...")
    finally:
        scheduler.stop_scheduler()
        print("Scheduler stopped.")
