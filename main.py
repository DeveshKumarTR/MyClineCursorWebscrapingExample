#!/usr/bin/env python3
"""
Main application for cursor-based web scraping with scheduling
Runs daily at 8:00 AM with 4-hour maximum duration and timeout boundary conditions
"""

import sys
import os
import time
import signal
import argparse
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from webscraper import CursorBasedScraper, ScrapingConfig
from scheduler import WebScrapingScheduler, ScrapingJobManager
from config import ConfigManager, WebsiteConfig, APP_SETTINGS, SAFETY_SETTINGS, validate_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('main_app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WebScrapingApp:
    """Main application class for web scraping with scheduling"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.job_manager = ScrapingJobManager()
        self.is_running = False
        self.shutdown_requested = False
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Create data directories
        self._create_directories()
        
        # Validate configuration
        self._validate_configuration()
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
        self.shutdown_requested = True
        self.stop()
    
    def _create_directories(self):
        """Create necessary directories"""
        directories = [
            APP_SETTINGS["data_directory"],
            APP_SETTINGS["backup_directory"],
            "logs"
        ]
        
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)
                logger.info(f"Created directory: {directory}")
    
    def _validate_configuration(self):
        """Validate application configuration"""
        errors = validate_config()
        if errors:
            logger.error("Configuration validation failed:")
            for error in errors:
                logger.error(f"  - {error}")
            sys.exit(1)
        else:
            logger.info("Configuration validation passed")
    
    def setup_jobs(self):
        """Setup scraping jobs from configuration"""
        websites = self.config_manager.get_all_configs()
        
        if not websites:
            logger.warning("No websites configured for scraping")
            return
        
        logger.info(f"Setting up {len(websites)} scraping jobs...")
        
        for name, website_config in websites.items():
            try:
                # Convert to scraping config
                scraping_config = website_config.to_scraping_config()
                
                # Apply safety settings
                scraping_config.delay_between_requests = max(
                    scraping_config.delay_between_requests,
                    SAFETY_SETTINGS["min_delay_between_requests"]
                )
                scraping_config.timeout = min(
                    scraping_config.timeout,
                    SAFETY_SETTINGS["request_timeout_seconds"]
                )
                scraping_config.max_retries = min(
                    scraping_config.max_retries,
                    SAFETY_SETTINGS["max_retries_per_request"]
                )
                
                # Add job to manager
                scheduler = self.job_manager.add_job(name, scraping_config)
                logger.info(f"Added job: {name} -> {website_config.base_url}")
                
            except Exception as e:
                logger.error(f"Failed to setup job for {name}: {e}")
    
    def start(self):
        """Start the application and all scheduled jobs"""
        if self.is_running:
            logger.warning("Application is already running")
            return
        
        logger.info("Starting Web Scraping Application...")
        logger.info(f"Schedule time: {APP_SETTINGS['schedule_time']}")
        logger.info(f"Maximum duration: {APP_SETTINGS['max_duration_hours']} hours")
        
        try:
            # Setup jobs
            self.setup_jobs()
            
            # Start all jobs
            self.job_manager.start_all_jobs()
            
            self.is_running = True
            logger.info("Application started successfully")
            
            # Print status
            self.print_status()
            
        except Exception as e:
            logger.error(f"Failed to start application: {e}")
            raise
    
    def stop(self):
        """Stop the application and all jobs"""
        if not self.is_running:
            logger.warning("Application is not running")
            return
        
        logger.info("Stopping Web Scraping Application...")
        
        try:
            # Stop all jobs
            self.job_manager.stop_all_jobs()
            
            self.is_running = False
            logger.info("Application stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping application: {e}")
    
    def run_job_now(self, job_name: str = None):
        """Run a specific job immediately or all jobs if no name provided"""
        if job_name:
            if job_name in self.job_manager.schedulers:
                scheduler = self.job_manager.schedulers[job_name]
                logger.info(f"Running job '{job_name}' immediately...")
                job_thread = scheduler.run_job_now()
                return job_thread
            else:
                logger.error(f"Job '{job_name}' not found")
                return None
        else:
            # Run all jobs
            logger.info("Running all jobs immediately...")
            threads = []
            for name, scheduler in self.job_manager.schedulers.items():
                thread = scheduler.run_job_now()
                threads.append((name, thread))
            return threads
    
    def print_status(self):
        """Print current application status"""
        status = self.get_status()
        
        print("\n" + "="*60)
        print("WEB SCRAPING APPLICATION STATUS")
        print("="*60)
        print(f"Application Running: {status['app_running']}")
        print(f"Current Time: {status['current_time']}")
        print(f"Total Jobs: {status['total_jobs']}")
        print(f"Jobs Running: {sum(1 for job in status['jobs'].values() if job['is_running'])}")
        
        print("\nJOB DETAILS:")
        print("-" * 40)
        for job_name, job_status in status['jobs'].items():
            print(f"Job: {job_name}")
            print(f"  Running: {job_status['is_running']}")
            if job_status.get('next_run'):
                next_run = datetime.fromisoformat(job_status['next_run'])
                print(f"  Next Run: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
            if job_status.get('last_run_stats'):
                stats = job_status['last_run_stats']
                if 'total_records' in stats:
                    print(f"  Last Run Records: {stats['total_records']}")
                if 'elapsed_time_hours' in stats:
                    print(f"  Last Run Duration: {stats['elapsed_time_hours']:.2f} hours")
            print()
        
        print("="*60)
    
    def get_status(self) -> Dict[str, Any]:
        """Get detailed application status"""
        return {
            'app_running': self.is_running,
            'current_time': datetime.now().isoformat(),
            'total_jobs': len(self.job_manager.schedulers),
            'jobs': {name: scheduler.get_scheduler_status() 
                    for name, scheduler in self.job_manager.schedulers.items()},
            'config_websites': len(self.config_manager.websites),
            'app_settings': APP_SETTINGS,
            'safety_settings': SAFETY_SETTINGS
        }
    
    def add_website(self, name: str, url: str, **kwargs):
        """Add a new website to scrape"""
        website_config = WebsiteConfig(
            name=name,
            base_url=url,
            **kwargs
        )
        
        self.config_manager.add_website(website_config)
        logger.info(f"Added website: {name} -> {url}")
        
        # If app is running, add the job immediately
        if self.is_running:
            scraping_config = website_config.to_scraping_config()
            self.job_manager.add_job(name, scraping_config)
            scheduler = self.job_manager.schedulers[name]
            scheduler.start_scheduler()
            logger.info(f"Started scheduler for new website: {name}")
    
    def remove_website(self, name: str):
        """Remove a website from scraping"""
        # Remove from job manager if running
        if self.is_running and name in self.job_manager.schedulers:
            self.job_manager.remove_job(name)
        
        # Remove from config
        if self.config_manager.remove_website(name):
            logger.info(f"Removed website: {name}")
        else:
            logger.warning(f"Website not found: {name}")
    
    def run_forever(self):
        """Run the application indefinitely"""
        logger.info("Running application indefinitely. Press Ctrl+C to stop.")
        
        try:
            while self.is_running and not self.shutdown_requested:
                time.sleep(60)  # Check every minute
                
                # Optionally print status periodically
                if datetime.now().minute % 30 == 0:  # Every 30 minutes
                    self.print_status()
                    
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            self.stop()

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Cursor-based Web Scraping Application")
    parser.add_argument('--run-now', '-r', metavar='JOB_NAME', 
                       help='Run a specific job immediately (or all jobs if no name provided)')
    parser.add_argument('--status', '-s', action='store_true',
                       help='Show application status')
    parser.add_argument('--add-website', '-a', nargs=2, metavar=('NAME', 'URL'),
                       help='Add a new website to scrape')
    parser.add_argument('--remove-website', '-d', metavar='NAME',
                       help='Remove a website from scraping')
    parser.add_argument('--list-websites', '-l', action='store_true',
                       help='List all configured websites')
    parser.add_argument('--daemon', action='store_true',
                       help='Run as daemon (indefinitely)')
    parser.add_argument('--test', '-t', action='store_true',
                       help='Run in test mode (immediate execution)')
    
    args = parser.parse_args()
    
    # Create application instance
    app = WebScrapingApp()
    
    try:
        if args.list_websites:
            print("Configured websites:")
            for name in app.config_manager.list_websites():
                website = app.config_manager.get_website(name)
                print(f"  - {name}: {website.base_url}")
            return
        
        if args.add_website:
            name, url = args.add_website
            app.add_website(name, url)
            print(f"Added website: {name} -> {url}")
            return
        
        if args.remove_website:
            app.remove_website(args.remove_website)
            return
        
        # Start the application
        app.start()
        
        if args.status:
            app.print_status()
            return
        
        if args.run_now:
            if args.run_now == 'all':
                threads = app.run_job_now()
                print(f"Started {len(threads)} jobs immediately")
                # Wait for all jobs to complete
                for name, thread in threads:
                    thread.join()
                    print(f"Job '{name}' completed")
            else:
                thread = app.run_job_now(args.run_now)
                if thread:
                    print(f"Job '{args.run_now}' started")
                    thread.join()
                    print(f"Job '{args.run_now}' completed")
            
            app.print_status()
            return
        
        if args.test:
            print("Running in test mode...")
            threads = app.run_job_now()
            for name, thread in threads:
                thread.join()
            app.print_status()
            return
        
        if args.daemon:
            app.run_forever()
        else:
            print("Application started. Use --daemon to run indefinitely.")
            print("Current status:")
            app.print_status()
    
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)
    finally:
        app.stop()

if __name__ == "__main__":
    main()
