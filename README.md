# Cursor-Based Web Scraping Application

A robust, scheduled web scraping application with cursor-based pagination, built-in timeout handling, and comprehensive boundary conditions. Designed to run daily at 8:00 AM with a maximum duration of 4 hours.

## Features

### Core Functionality
- **Cursor-Based Pagination**: Efficiently handles large datasets using cursor-based navigation
- **Scheduled Execution**: Automatically runs daily at 8:00 AM
- **Timeout Protection**: Built-in 4-hour maximum duration with graceful shutdown
- **Boundary Conditions**: Multiple safety mechanisms to prevent timeouts and server overload
- **Retry Logic**: Intelligent retry mechanism with exponential backoff
- **Rate Limiting**: Configurable delays between requests to respect server limits

### Safety & Reliability
- **Graceful Error Handling**: Continues operation despite individual request failures
- **Resource Monitoring**: Tracks memory usage and disk space
- **Logging**: Comprehensive logging with multiple levels and file rotation
- **Signal Handling**: Proper shutdown on system signals (SIGINT, SIGTERM)
- **Configuration Validation**: Validates all settings before execution

### Management Features
- **Multi-Website Support**: Configure and manage multiple scraping targets
- **Real-Time Status**: Monitor running jobs and view statistics
- **Manual Execution**: Run jobs immediately for testing or urgent needs
- **Dynamic Configuration**: Add/remove websites without restarting

## Installation

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Setup
1. Clone or download the project files
2. Navigate to the project directory:
   ```bash
   cd webscraper_project
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

### Default Configuration
The application comes with default configurations for testing:
- **jsonplaceholder**: Sample API for testing
- **httpbin**: HTTP testing service

### Adding Custom Websites
You can add websites through the command line or by editing the configuration file:

#### Command Line
```bash
python main.py --add-website mysite "https://api.example.com/data"
```

#### Configuration File
Edit `scraping_config.json` (created automatically on first run):
```json
{
  "websites": {
    "mysite": {
      "name": "mysite",
      "base_url": "https://api.example.com/data",
      "max_pages": 100,
      "delay_between_requests": 2.0,
      "timeout": 30,
      "max_retries": 3,
      "cursor_field": "next_cursor"
    }
  }
}
```

### Safety Settings
Key safety parameters in `config.py`:
- `min_delay_between_requests`: Minimum 0.5 seconds between requests
- `request_timeout_seconds`: 30-second timeout per request
- `max_retries_per_request`: Maximum 3 retry attempts
- `rate_limit_backoff_seconds`: 60-second backoff for rate limiting

## Usage

### Basic Commands

#### Start the Scheduler (Daemon Mode)
```bash
python main.py --daemon
```
This starts the application and runs indefinitely, executing scraping jobs daily at 8:00 AM.

#### Run Jobs Immediately
```bash
# Run all configured jobs now
python main.py --test

# Run a specific job
python main.py --run-now jsonplaceholder

# Run all jobs immediately
python main.py --run-now all
```

#### Check Status
```bash
python main.py --status
```

#### List Configured Websites
```bash
python main.py --list-websites
```

#### Manage Websites
```bash
# Add a website
python main.py --add-website myapi "https://api.example.com/posts"

# Remove a website
python main.py --remove-website myapi
```

### Advanced Usage

#### Custom Website Configuration
```python
from config import WebsiteConfig, ConfigManager

# Create custom configuration
config = WebsiteConfig(
    name="custom_api",
    base_url="https://api.example.com/posts",
    max_pages=50,
    delay_between_requests=1.5,
    timeout=45,
    custom_headers={"Authorization": "Bearer token123"},
    cursor_field="next_page_token"
)

# Add to configuration
config_manager = ConfigManager()
config_manager.add_website(config)
```

#### Programmatic Usage
```python
from main import WebScrapingApp

app = WebScrapingApp()
app.start()

# Run a job immediately
thread = app.run_job_now("jsonplaceholder")
thread.join()  # Wait for completion

# Check status
status = app.get_status()
print(status)

app.stop()
```

## Architecture

### Core Components

1. **webscraper.py**: Core scraping engine with cursor-based pagination
2. **scheduler.py**: Job scheduling and management
3. **config.py**: Configuration management and validation
4. **main.py**: Main application and CLI interface

### Key Classes

#### CursorBasedScraper
- Handles cursor-based pagination
- Implements timeout and retry logic
- Manages request sessions and headers
- Provides data extraction and storage

#### WebScrapingScheduler
- Manages daily 8:00 AM scheduling
- Enforces 4-hour maximum duration
- Handles job lifecycle and cleanup
- Provides status monitoring

#### WebScrapingApp
- Main application controller
- Manages multiple scraping jobs
- Provides CLI interface
- Handles graceful shutdown

## Boundary Conditions & Safety

### Timeout Prevention
1. **Maximum Duration**: Hard limit of 4 hours per execution
2. **Request Timeout**: 30-second timeout per HTTP request
3. **Retry Limits**: Maximum 3 retries per failed request
4. **Rate Limiting**: Automatic backoff on HTTP 429 responses

### Error Handling
1. **Connection Errors**: Automatic retry with exponential backoff
2. **HTTP Errors**: Graceful handling of 4xx/5xx responses
3. **Data Errors**: Continue operation despite parsing failures
4. **Resource Limits**: Monitor memory and disk usage

### Safety Mechanisms
1. **Minimum Delays**: Enforced minimum delay between requests
2. **Graceful Shutdown**: Proper cleanup on interruption
3. **Resource Monitoring**: Track system resource usage
4. **Configuration Validation**: Validate all settings before execution

## Output Files

### Data Files
- `scheduled_scrape_YYYYMMDD_HHMMSS.json`: Scraped data with timestamps
- `scraping_stats_YYYYMMDD_HHMMSS.json`: Execution statistics

### Log Files
- `webscraper.log`: Core scraping operations
- `scheduler.log`: Scheduling and job management
- `main_app.log`: Application-level events

### Configuration Files
- `scraping_config.json`: Website configurations
- Auto-created directories: `scraped_data/`, `backups/`, `logs/`

## Monitoring & Maintenance

### Status Monitoring
```bash
# Check current status
python main.py --status

# View recent logs
tail -f webscraper.log
tail -f scheduler.log
```

### Performance Tuning
Adjust these parameters in `config.py` based on your needs:
- `delay_between_requests`: Balance speed vs. server load
- `max_pages`: Limit data volume per execution
- `timeout`: Adjust for slow-responding servers
- `max_retries`: Balance reliability vs. execution time

### Troubleshooting

#### Common Issues
1. **Jobs not starting**: Check system time and schedule configuration
2. **Timeout errors**: Increase `timeout` and `delay_between_requests`
3. **Rate limiting**: Increase delays or implement custom backoff
4. **Memory issues**: Reduce `max_pages` or implement data streaming

#### Debug Mode
Enable debug logging by modifying the logging level in the respective modules:
```python
logging.basicConfig(level=logging.DEBUG)
```

## Customization

### Custom Data Extraction
Override the `_extract_data_from_response` method in `CursorBasedScraper`:
```python
def _extract_data_from_response(self, response):
    # Custom extraction logic
    if 'application/json' in response.headers.get('content-type', ''):
        data = response.json()
        # Extract specific fields
        return {
            'items': data.get('items', []),
            'metadata': data.get('meta', {})
        }
    return {}
```

### Custom Cursor Logic
Override the `_get_next_cursor` method:
```python
def _get_next_cursor(self, response_data):
    # Custom cursor extraction
    if 'pagination' in response_data:
        return response_data['pagination'].get('next_token')
    return None
```

## Security Considerations

1. **API Keys**: Store sensitive data in environment variables
2. **Rate Limiting**: Respect server rate limits to avoid IP blocking
3. **User Agents**: Use realistic user agent strings
4. **Headers**: Include appropriate headers to appear legitimate
5. **Delays**: Implement human-like delays between requests

## License

This project is provided as-is for educational and development purposes. Please ensure compliance with website terms of service and applicable laws when scraping data.

## Support

For issues or questions:
1. Check the log files for error details
2. Verify configuration settings
3. Test with default configurations first
4. Review boundary conditions and safety settings

## Version History

- **v1.0**: Initial release with cursor-based scraping and scheduling
- Features: Daily 8:00 AM scheduling, 4-hour timeout, boundary conditions
- Safety: Retry logic, rate limiting, graceful error handling
