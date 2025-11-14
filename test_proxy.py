# test_proxy.py
import asyncio
import random
from pathlib import Path

from selenium_driverless.webdriver import Chrome
from selenium_driverless.types.options import Options
from proxy_extension import add_proxy_extension


def load_proxies(proxy_file: str = "proxies.txt") -> list:
    """Load proxies from file"""
    proxy_path = Path(proxy_file)
    if not proxy_path.exists():
        raise FileNotFoundError(f"Proxy file not found: {proxy_path}")
    proxies = [line.strip() for line in proxy_path.read_text().splitlines() if line.strip()]
    if not proxies:
        raise ValueError("No proxies found in file")
    return proxies


async def main():
    # --- 1. Load proxy from file ---
    proxies = load_proxies("proxies.txt")
    PROXY = random.choice(proxies)  # Randomly select a proxy
    print(f"Loaded {len(proxies)} proxies, using: {PROXY}")
    
    # --- 2. Setup Chrome options ---
    options = Options()
    # options.headless = False  # ← CORRECT WAY TO SET HEADLESS
    options.headless = True   # ← Use this for headless mode

    # --- 3. Start driver ---
    driver = await Chrome(options=options)
    print("Driver started")

    # --- 4. Apply proxy ---
    print(f"Applying proxy: {PROXY}")
    crx_path, driver = await add_proxy_extension(driver, PROXY, options=options)
    print(f"Extension loaded: {crx_path}")

    await asyncio.sleep(3)

    # --- 4. Test IP ---
    await driver.get("https://ipinfo.io/json")
    await asyncio.sleep(3)
    print("=== IP INFO ===")
    print(await driver.page_source)

    # --- 5. Screenshot ---
    await driver.save_screenshot("proof.png")
    print("Screenshot saved → proof.png")

    await driver.quit()
    print("Done!")


if __name__ == "__main__":
    asyncio.run(main())