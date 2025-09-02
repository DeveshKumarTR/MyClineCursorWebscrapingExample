"""
Configuration file for web scraping application
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import json
import os

@dataclass
class WebsiteConfig:
    """Configuration for a specific website to scrape"""
    name: str
    base_url: str
    max_pages: int = 100
    delay_between_requests: float = 2.0
    timeout: int = 30
    max_retries: int = 3
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    custom_headers: Dict[str, str] = None
    cursor_field: str = "next_cursor"  # Field name for cursor in API responses
    data_extraction_rules: Dict[str, str] = None  # Custom extraction rules
    
    def to_scraping_config(self):
        """Convert to ScrapingConfig object"""
        from webscraper import ScrapingConfig
        
        headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        if self.custom_headers:
            headers.update(self.custom_headers)
        
        return ScrapingConfig(
            base_url=self.base_url,
            max_pages=self.max_pages,
            delay_between_requests=self.delay_between_requests,
            timeout=self.timeout,
            max_retries=self.max_retries,
            user_agent=self.user_agent,
            headers=headers
        )

class ConfigManager:
    """Manager for loading and saving configurations"""
    
    def __init__(self, config_file: str = "scraping_config.json"):
        self.config_file = config_file
        self.websites = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.websites = {}
                for name, config_data in data.get('websites', {}).items():
                    self.websites[name] = WebsiteConfig(**config_data)
                
                print(f"Loaded configuration for {len(self.websites)} websites")
            except Exception as e:
                print(f"Error loading config: {e}")
                self._create_default_config()
        else:
            self._create_default_config()
    
    def _create_default_config(self):
        """Create default configuration"""
        self.websites = {
            "jsonplaceholder": WebsiteConfig(
                name="jsonplaceholder",
                base_url="https://jsonplaceholder.typicode.com/posts",
                max_pages=10,
                delay_between_requests=1.0,
                timeout=30,
                cursor_field="id"
            ),
            "httpbin": WebsiteConfig(
                name="httpbin",
                base_url="https://httpbin.org/json",
                max_pages=5,
                delay_between_requests=2.0,
                timeout=30
            )
        }
        self.save_config()
    
    def save_config(self):
        """Save configuration to file"""
        try:
            data = {
                'websites': {}
            }
            
            for name, config in self.websites.items():
                data['websites'][name] = {
                    'name': config.name,
                    'base_url': config.base_url,
                    'max_pages': config.max_pages,
                    'delay_between_requests': config.delay_between_requests,
                    'timeout': config.timeout,
                    'max_retries': config.max_retries,
                    'user_agent': config.user_agent,
                    'custom_headers': config.custom_headers,
                    'cursor_field': config.cursor_field,
                    'data_extraction_rules': config.data_extraction_rules
                }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"Configuration saved to {self.config_file}")
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def add_website(self, config: WebsiteConfig):
        """Add a new website configuration"""
        self.websites[config.name] = config
        self.save_config()
    
    def remove_website(self, name: str):
        """Remove a website configuration"""
        if name in self.websites:
            del self.websites[name]
            self.save_config()
            return True
        return False
    
    def get_website(self, name: str) -> Optional[WebsiteConfig]:
        """Get website configuration by name"""
        return self.websites.get(name)
    
    def list_websites(self) -> List[str]:
        """List all configured websites"""
        return list(self.websites.keys())
    
    def get_all_configs(self) -> Dict[str, WebsiteConfig]:
        """Get all website configurations"""
        return self.websites.copy()

# Application settings
APP_SETTINGS = {
    "schedule_time": "08:00",  # Daily schedule time
    "max_duration_hours": 4,   # Maximum scraping duration
    "log_level": "INFO",
    "data_directory": "scraped_data",
    "backup_directory": "backups",
    "max_log_files": 10,
    "enable_email_notifications": False,
    "email_settings": {
        "smtp_server": "",
        "smtp_port": 587,
        "username": "",
        "password": "",
        "recipients": []
    }
}

# Boundary conditions and safety settings
SAFETY_SETTINGS = {
    "min_delay_between_requests": 0.5,  # Minimum delay to prevent server overload
    "max_concurrent_jobs": 3,           # Maximum concurrent scraping jobs
    "request_timeout_seconds": 30,      # Request timeout
    "max_retries_per_request": 3,       # Maximum retries for failed requests
    "rate_limit_backoff_seconds": 60,   # Backoff time for rate limiting
    "memory_usage_threshold_mb": 1000,  # Memory usage threshold
    "disk_space_threshold_gb": 1,       # Minimum disk space required
    "max_file_size_mb": 100,           # Maximum size for output files
}

# Error handling settings
ERROR_HANDLING = {
    "continue_on_error": True,          # Continue scraping on non-critical errors
    "max_consecutive_errors": 5,        # Stop after this many consecutive errors
    "error_cooldown_minutes": 10,       # Wait time after error threshold reached
    "auto_restart_on_failure": True,    # Auto-restart scheduler on failure
    "notification_on_error": True,      # Send notifications on errors
}

def validate_config():
    """Validate configuration settings"""
    errors = []
    
    # Validate schedule time format
    try:
        from datetime import datetime
        datetime.strptime(APP_SETTINGS["schedule_time"], "%H:%M")
    except ValueError:
        errors.append("Invalid schedule_time format. Use HH:MM format.")
    
    # Validate duration
    if APP_SETTINGS["max_duration_hours"] <= 0 or APP_SETTINGS["max_duration_hours"] > 24:
        errors.append("max_duration_hours must be between 1 and 24.")
    
    # Validate safety settings
    if SAFETY_SETTINGS["min_delay_between_requests"] < 0.1:
        errors.append("min_delay_between_requests must be at least 0.1 seconds.")
    
    if SAFETY_SETTINGS["request_timeout_seconds"] < 5:
        errors.append("request_timeout_seconds must be at least 5 seconds.")
    
    return errors

if __name__ == "__main__":
    # Test configuration
    config_manager = ConfigManager()
    
    print("Available websites:")
    for name in config_manager.list_websites():
        website = config_manager.get_website(name)
        print(f"  - {name}: {website.base_url}")
    
    # Validate configuration
    errors = validate_config()
    if errors:
        print("\nConfiguration errors:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("\nConfiguration is valid.")
