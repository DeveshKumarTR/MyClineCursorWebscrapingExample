import requests
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import threading
from urllib.parse import urljoin, urlparse
import random

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('webscraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ScrapingConfig:
    """Configuration for web scraping operations"""
    base_url: str
    max_pages: int = 100
    delay_between_requests: float = 1.0
    timeout: int = 30
    max_retries: int = 3
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    headers: Dict[str, str] = None
    
    def __post_init__(self):
        if self.headers is None:
            self.headers = {
                'User-Agent': self.user_agent,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }

class CursorBasedScraper:
    """Cursor-based web scraper with timeout handling and boundary conditions"""
    
    def __init__(self, config: ScrapingConfig):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(config.headers)
        self.scraped_data = []
        self.current_cursor = None
        self.start_time = None
        self.max_duration = 4 * 3600  # 4 hours in seconds
        self.is_running = False
        self.stop_event = threading.Event()
        
    def _check_timeout_boundary(self) -> bool:
        """Check if scraping should stop due to time boundary"""
        if self.start_time is None:
            return False
            
        elapsed_time = time.time() - self.start_time
        if elapsed_time >= self.max_duration:
            logger.warning(f"Maximum duration of {self.max_duration/3600} hours reached. Stopping scraper.")
            return True
        return False
    
    def _check_stop_conditions(self) -> bool:
        """Check various stop conditions"""
        # Check timeout boundary
        if self._check_timeout_boundary():
            return True
            
        # Check manual stop event
        if self.stop_event.is_set():
            logger.info("Manual stop event triggered.")
            return True
            
        return False
    
    def _make_request_with_retry(self, url: str, params: Dict = None) -> Optional[requests.Response]:
        """Make HTTP request with retry logic and timeout handling"""
        for attempt in range(self.config.max_retries):
            try:
                # Add random delay to avoid being blocked
                if attempt > 0:
                    delay = self.config.delay_between_requests * (2 ** attempt) + random.uniform(0, 1)
                    time.sleep(delay)
                
                response = self.session.get(
                    url, 
                    params=params, 
                    timeout=self.config.timeout,
                    allow_redirects=True
                )
                
                # Check for successful response
                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # Rate limited
                    logger.warning(f"Rate limited. Waiting before retry. Attempt {attempt + 1}")
                    time.sleep(60)  # Wait 1 minute for rate limit
                    continue
                else:
                    logger.warning(f"HTTP {response.status_code} for {url}. Attempt {attempt + 1}")
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout for {url}. Attempt {attempt + 1}")
            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error for {url}. Attempt {attempt + 1}")
            except requests.exceptions.RequestException as e:
                logger.error(f"Request exception for {url}: {e}. Attempt {attempt + 1}")
        
        logger.error(f"Failed to fetch {url} after {self.config.max_retries} attempts")
        return None
    
    def _extract_data_from_response(self, response: requests.Response) -> Dict[str, Any]:
        """Extract data from response - override this method for specific sites"""
        try:
            # Try to parse as JSON first
            if 'application/json' in response.headers.get('content-type', ''):
                return response.json()
            else:
                # For HTML responses, return basic info
                return {
                    'url': response.url,
                    'status_code': response.status_code,
                    'content_length': len(response.content),
                    'timestamp': datetime.now().isoformat(),
                    'headers': dict(response.headers)
                }
        except Exception as e:
            logger.error(f"Error extracting data: {e}")
            return {}
    
    def _get_next_cursor(self, response_data: Dict[str, Any]) -> Optional[str]:
        """Extract next cursor from response - override this method for specific pagination"""
        # Generic cursor extraction logic
        if isinstance(response_data, dict):
            # Common cursor field names
            cursor_fields = ['next_cursor', 'cursor', 'next_page_token', 'continuation_token']
            for field in cursor_fields:
                if field in response_data:
                    return response_data[field]
            
            # Check for pagination info
            if 'pagination' in response_data:
                pagination = response_data['pagination']
                if 'next' in pagination:
                    return pagination['next']
        
        return None
    
    def _build_request_url(self, cursor: Optional[str] = None) -> str:
        """Build request URL with cursor parameter"""
        if cursor:
            separator = '&' if '?' in self.config.base_url else '?'
            return f"{self.config.base_url}{separator}cursor={cursor}"
        return self.config.base_url
    
    def scrape_with_cursor(self) -> List[Dict[str, Any]]:
        """Main scraping method using cursor-based pagination"""
        self.start_time = time.time()
        self.is_running = True
        self.scraped_data = []
        page_count = 0
        
        logger.info(f"Starting cursor-based scraping from {self.config.base_url}")
        logger.info(f"Maximum duration: {self.max_duration/3600} hours")
        
        try:
            while page_count < self.config.max_pages:
                # Check stop conditions
                if self._check_stop_conditions():
                    break
                
                # Build URL with current cursor
                url = self._build_request_url(self.current_cursor)
                logger.info(f"Scraping page {page_count + 1} with cursor: {self.current_cursor}")
                
                # Make request
                response = self._make_request_with_retry(url)
                if response is None:
                    logger.error("Failed to get response, stopping scraper")
                    break
                
                # Extract data
                data = self._extract_data_from_response(response)
                if not data:
                    logger.warning("No data extracted from response")
                    break
                
                # Store data
                self.scraped_data.append({
                    'page': page_count + 1,
                    'cursor': self.current_cursor,
                    'data': data,
                    'scraped_at': datetime.now().isoformat()
                })
                
                # Get next cursor
                next_cursor = self._get_next_cursor(data)
                if next_cursor is None or next_cursor == self.current_cursor:
                    logger.info("No more pages to scrape (no next cursor)")
                    break
                
                self.current_cursor = next_cursor
                page_count += 1
                
                # Delay between requests
                time.sleep(self.config.delay_between_requests)
                
                # Log progress
                elapsed_time = time.time() - self.start_time
                logger.info(f"Scraped {page_count} pages in {elapsed_time:.2f} seconds")
        
        except KeyboardInterrupt:
            logger.info("Scraping interrupted by user")
        except Exception as e:
            logger.error(f"Unexpected error during scraping: {e}")
        finally:
            self.is_running = False
            elapsed_time = time.time() - self.start_time
            logger.info(f"Scraping completed. Total pages: {len(self.scraped_data)}, Duration: {elapsed_time:.2f} seconds")
        
        return self.scraped_data
    
    def save_data(self, filename: str = None) -> str:
        """Save scraped data to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"scraped_data_{timestamp}.json"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.scraped_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Data saved to {filename}")
            return filename
        except Exception as e:
            logger.error(f"Error saving data: {e}")
            return ""
    
    def stop_scraping(self):
        """Stop the scraping process"""
        self.stop_event.set()
        logger.info("Stop signal sent to scraper")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        if not self.start_time:
            return {}
        
        elapsed_time = time.time() - self.start_time if self.is_running else 0
        return {
            'pages_scraped': len(self.scraped_data),
            'elapsed_time_seconds': elapsed_time,
            'elapsed_time_hours': elapsed_time / 3600,
            'is_running': self.is_running,
            'current_cursor': self.current_cursor,
            'max_duration_hours': self.max_duration / 3600,
            'time_remaining_hours': max(0, (self.max_duration - elapsed_time) / 3600) if self.is_running else 0
        }

# Example usage and testing
if __name__ == "__main__":
    # Example configuration for a hypothetical API
    config = ScrapingConfig(
        base_url="https://jsonplaceholder.typicode.com/posts",
        max_pages=10,
        delay_between_requests=2.0,
        timeout=30
    )
    
    scraper = CursorBasedScraper(config)
    
    # Start scraping
    data = scraper.scrape_with_cursor()
    
    # Save data
    filename = scraper.save_data()
    
    # Print stats
    stats = scraper.get_stats()
    print(f"Scraping completed: {json.dumps(stats, indent=2)}")
