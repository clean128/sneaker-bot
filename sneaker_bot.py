# sneaker_bot.py
import asyncio
import json
import random
import time
from pathlib import Path
from typing import List, Optional

from selenium_driverless.webdriver import Chrome
from selenium_driverless.types.options import Options
from proxy_extension import add_proxy_extension


class SneakerProxyBot:
    def __init__(
        self,
        proxy_file: str = "proxies.txt",
        headless: bool = True,
        max_retries: int = 3,
        delay_between_tasks: float = 2.0,
    ):
        self.proxy_file = Path(proxy_file)
        self.headless = headless
        self.max_retries = max_retries
        self.delay = delay_between_tasks
        self.proxies = self._load_proxies()
        self.driver: Optional[Chrome] = None
        self.current_proxy = None

    def _load_proxies(self) -> List[str]:
        if not self.proxy_file.exists():
            raise FileNotFoundError(f"Proxy file not found: {self.proxy_file}")
        proxies = [line.strip() for line in self.proxy_file.read_text().splitlines() if line.strip()]
        if not proxies:
            raise ValueError("No proxies found in file")
        print(f"Loaded {len(proxies)} proxies")
        return proxies

    async def start(self):
        """Start driver with first proxy"""
        proxy = random.choice(self.proxies)
        self.current_proxy = proxy
        print(f"Starting with proxy: {proxy}")
        await self._init_driver_with_proxy(proxy)

    async def _init_driver_with_proxy(self, proxy: str):
        options = Options()
        options.headless = self.headless
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--exclude-switches=enable-automation")

        self.driver = await Chrome(options=options)
        crx_path, self.driver = await add_proxy_extension(self.driver, proxy, options=options)
        print(f"Proxy extension loaded: {crx_path}")

        await asyncio.sleep(3)

    async def rotate_proxy(self):
        """Rotate to a new random proxy (restarts driver)"""
        old = self.current_proxy
        await self.driver.quit()
        
        # Get available proxies (excluding current one)
        available = [p for p in self.proxies if p != old]
        
        # If no other proxies available, reuse the current one
        if not available:
            print(f"Only one proxy available, reusing: {old}")
            new_proxy = old
        else:
            new_proxy = random.choice(available)
        
        self.current_proxy = new_proxy
        print(f"Rotating proxy → {new_proxy}")
        await self._init_driver_with_proxy(new_proxy)
        await asyncio.sleep(2)

    async def get(self, url: str, wait: float = 5.0, timeout: float = 60.0) -> str:
        """Get page with retry + rotation on fail"""
        for attempt in range(1, self.max_retries + 1):
            try:
                print(f"[{attempt}/{self.max_retries}] GET {url}")
                await self.driver.get(url, timeout=timeout)
                await asyncio.sleep(wait)
                return await self.driver.page_source
            except Exception as e:
                print(f"Failed (attempt {attempt}): {e}")
                if attempt < self.max_retries:
                    await self.rotate_proxy()
                else:
                    raise
        return ""

    async def screenshot(self, name: str = "proof.png"):
        path = f"screenshots/{name}"
        Path(path).parent.mkdir(exist_ok=True)
        await self.driver.save_screenshot(path)
        print(f"Screenshot → {path}")

    async def check_ip(self):
        """Verify current IP"""
        try:
            await self.driver.get("https://ipinfo.io/json", timeout=30)
            await asyncio.sleep(3)
            page_source = await self.driver.page_source
            
            # Extract JSON from page source (might be wrapped in HTML)
            # Try to find JSON in <pre> tag or extract directly
            if "<pre>" in page_source:
                # Extract JSON from <pre> tag
                start = page_source.find("<pre>") + 5
                end = page_source.find("</pre>")
                json_str = page_source[start:end].strip()
            elif page_source.strip().startswith("{"):
                # Direct JSON
                json_str = page_source.strip()
            else:
                # Try to extract full JSON object (handles nested objects)
                # Find the first { and match balanced braces
                start_idx = page_source.find("{")
                if start_idx == -1:
                    raise ValueError("No JSON found in page source")
                
                brace_count = 0
                end_idx = start_idx
                for i in range(start_idx, len(page_source)):
                    if page_source[i] == "{":
                        brace_count += 1
                    elif page_source[i] == "}":
                        brace_count -= 1
                        if brace_count == 0:
                            end_idx = i + 1
                            break
                
                json_str = page_source[start_idx:end_idx].strip()
            
            data = json.loads(json_str)
            print(f"CURRENT IP: {data.get('ip')} | {data.get('city')}, {data.get('country')}")
            return data.get("ip")
        except Exception as e:
            print(f"IP check failed: {e}")
            return None

    async def run_task(self, url: str):
        """Example sneaker task"""
        print(f"\n=== TASK: {url} ===")
        await self.check_ip()
        await self.get(url)
        await self.screenshot(f"task_{int(time.time())}.png")
        await asyncio.sleep(self.delay)

    async def close(self):
        if self.driver:
            await self.driver.quit()
            print("Driver closed")


# ================================
# USAGE EXAMPLE
# ================================
async def main():
    bot = SneakerProxyBot(
        proxy_file="proxies.txt",
        headless=True,           # Set False to see browser
        max_retries=3,
        delay_between_tasks=2.0
    )

    await bot.start()

    # Run multiple tasks
    tasks = [
        "https://www.nike.com/launch/t/air-jordan-1-high-og-chicago",
        "https://www.adidas.com/us/yeezy",
        "https://stockx.com/search?s=Jordan",
    ]

    for url in tasks:
        try:
            await bot.run_task(url)
        except Exception as e:
            print(f"Task failed permanently: {e}")
            await bot.rotate_proxy()

    await bot.close()


if __name__ == "__main__":
    asyncio.run(main())