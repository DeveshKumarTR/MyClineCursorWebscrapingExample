#!/usr/bin/env python3
"""
Test script for the web scraping application
"""

import sys
import os
import time
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    try:
        from webscraper import CursorBasedScraper, ScrapingConfig
        from scheduler import WebScrapingScheduler, ScrapingJobManager
        from config import ConfigManager, WebsiteConfig, validate_config
        from main import WebScrapingApp
        print("✓ All imports successful")
        return True
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_configuration():
    """Test configuration management"""
    print("\nTesting configuration...")
    try:
        from config import ConfigManager, validate_config
        
        # Test config validation
        errors = validate_config()
        if errors:
            print(f"✗ Configuration validation failed: {errors}")
            return False
        
        # Test config manager
        config_manager = ConfigManager()
        websites = config_manager.list_websites()
        print(f"✓ Configuration loaded with {len(websites)} websites: {websites}")
        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False

def test_scraper():
    """Test basic scraper functionality"""
    print("\nTesting scraper...")
    try:
        from webscraper import CursorBasedScraper, ScrapingConfig
        
        # Create test configuration
        config = ScrapingConfig(
            base_url="https://jsonplaceholder.typicode.com/posts/1",
            max_pages=1,
            delay_between_requests=0.5,
            timeout=10
        )
        
        scraper = CursorBasedScraper(config)
        
        # Test basic functionality
        stats = scraper.get_stats()
        print(f"✓ Scraper created, initial stats: {stats}")
        
        return True
    except Exception as e:
        print(f"✗ Scraper error: {e}")
        return False

def test_scheduler():
    """Test scheduler functionality"""
    print("\nTesting scheduler...")
    try:
        from scheduler import WebScrapingScheduler
        from webscraper import ScrapingConfig
        
        config = ScrapingConfig(
            base_url="https://jsonplaceholder.typicode.com/posts/1",
            max_pages=1,
            delay_between_requests=0.5,
            timeout=10
        )
        
        scheduler = WebScrapingScheduler(config)
        status = scheduler.get_scheduler_status()
        print(f"✓ Scheduler created, status: {status}")
        
        return True
    except Exception as e:
        print(f"✗ Scheduler error: {e}")
        return False

def test_main_app():
    """Test main application"""
    print("\nTesting main application...")
    try:
        from main import WebScrapingApp
        
        app = WebScrapingApp()
        print("✓ Main application created successfully")
        
        # Test status
        status = app.get_status()
        print(f"✓ Application status retrieved: {len(status)} keys")
        
        return True
    except Exception as e:
        print(f"✗ Main application error: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("WEB SCRAPING APPLICATION TEST SUITE")
    print("=" * 60)
    print(f"Test started at: {datetime.now()}")
    
    tests = [
        test_imports,
        test_configuration,
        test_scraper,
        test_scheduler,
        test_main_app
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 60)
    print(f"TEST RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! Application is ready to use.")
        print("\nNext steps:")
        print("1. Run 'python main.py --list-websites' to see configured sites")
        print("2. Run 'python main.py --test' to test scraping")
        print("3. Run 'python main.py --daemon' to start scheduled scraping")
    else:
        print("✗ Some tests failed. Please check the errors above.")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
