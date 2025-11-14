# Sneaker Proxy Auto-Auth Bot (selenium_driverless)

Automated sneaker bot with seamless HTTP proxy authentication. Uses `selenium-driverless` for headless Chrome automation with automatic proxy authentication via dynamically generated Chrome extensions. No popups, no manual intervention.

## Features

- ✅ **Automatic Proxy Authentication** - Dynamically creates Chrome extensions for seamless proxy auth
- ✅ **Proxy Rotation** - Automatically rotates proxies on failure with retry logic
- ✅ **Headless Mode** - Runs in headless mode by default (configurable)
- ✅ **IP Verification** - Built-in IP checking via ipinfo.io
- ✅ **Screenshot Capture** - Automatic screenshot saving for task verification
- ✅ **Retry Logic** - Configurable retry attempts with automatic proxy rotation
- ✅ **HTTP Proxy Support** - Works with ISP proxies (Bright Data, etc.)

## Installation

```bash
pip install -r requirements.txt
```

## Proxy Format

Add your proxies to `proxies.txt` (one per line):

```
http://username:password@host:port
```

Example:

```
http://brd-customer-hl_678s347-zone-isp_proxy2:7tkka3dd4oz4@brd.superproxy.io:33335
```

## Usage

### Basic Example

```python
import asyncio
from sneaker_bot import SneakerProxyBot

async def main():
    bot = SneakerProxyBot(
        proxy_file="proxies.txt",
        headless=True,           # Set False to see browser
        max_retries=3,
        delay_between_tasks=2.0
    )

    await bot.start()

    # Check current IP
    await bot.check_ip()

    # Navigate to a URL
    await bot.get("https://www.nike.com/launch/t/air-jordan-1-high-og-chicago")

    # Take screenshot
    await bot.screenshot("nike_page.png")

    # Rotate proxy manually
    await bot.rotate_proxy()

    await bot.close()

if __name__ == "__main__":
    asyncio.run(main())
```

### Running Multiple Tasks

```python
async def main():
    bot = SneakerProxyBot(proxy_file="proxies.txt", headless=True)
    await bot.start()

    tasks = [
        "https://www.nike.com/launch/t/air-jordan-1-high-og-chicago",
        "https://www.adidas.com/us/yeezy",
        "https://stockx.com/search?s=Jordan",
    ]

    for url in tasks:
        try:
            await bot.run_task(url)  # Includes IP check, get, and screenshot
        except Exception as e:
            print(f"Task failed: {e}")
            await bot.rotate_proxy()

    await bot.close()
```

### Testing Proxy Setup

```bash
python test_proxy.py
```

This will:

1. Load a random proxy from `proxies.txt`
2. Start Chrome with the proxy extension
3. Check IP via ipinfo.io
4. Save a screenshot as `proof.png`

## Configuration

### SneakerProxyBot Parameters

- `proxy_file` (str): Path to proxy file (default: `"proxies.txt"`)
- `headless` (bool): Run browser in headless mode (default: `True`)
- `max_retries` (int): Maximum retry attempts on failure (default: `3`)
- `delay_between_tasks` (float): Delay in seconds between tasks (default: `2.0`)

### Methods

- `start()` - Initialize driver with a random proxy
- `get(url, wait=5.0, timeout=60.0)` - Navigate to URL with retry logic
- `rotate_proxy()` - Switch to a new random proxy
- `check_ip()` - Verify current IP address
- `screenshot(name="proof.png")` - Save screenshot to `screenshots/` directory
- `run_task(url)` - Complete task: IP check → navigate → screenshot
- `close()` - Close the browser driver

## How It Works

1. **Proxy Extension Creation**: `proxy_extension.py` dynamically generates a Chrome extension (Manifest V3) that:

   - Configures proxy settings via `chrome.proxy.settings`
   - Handles authentication via `chrome.webRequest.onAuthRequired`
   - Packs the extension as a `.crx` file

2. **Proxy Rotation**: On failure, the bot:

   - Closes the current driver
   - Selects a new random proxy (excluding the failed one)
   - Creates a new extension for the new proxy
   - Restarts the driver with the new extension

3. **Retry Logic**: The `get()` method automatically retries failed requests up to `max_retries` times, rotating proxies between attempts.

## File Structure

```
sneaker-bot/
├── sneaker_bot.py      # Main bot class
├── proxy_extension.py  # Chrome extension generator
├── test_proxy.py       # Proxy testing script
├── proxies.txt         # Proxy list (one per line)
├── requirements.txt    # Python dependencies
└── screenshots/        # Screenshot output directory
```

## Requirements

- Python 3.7+
- `selenium-driverless>=1.7.0`
- Chrome/Chromium browser installed

## Notes

- Proxies must be in HTTP format with authentication
- The extension is created in a temporary directory and cleaned up automatically
- Screenshots are saved to the `screenshots/` directory (created automatically)
- The bot uses random proxy selection for load distribution
