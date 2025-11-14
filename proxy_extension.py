# proxy_extension.py
import asyncio
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Optional, Tuple

from selenium_driverless.webdriver import Chrome
from selenium_driverless.types.options import Options


async def add_proxy_extension(
    driver: Chrome,
    proxy: str,
    extension_dir: Optional[str] = None,
    options: Optional[Options] = None,
) -> Tuple[str, Chrome]:
    if not proxy.startswith("http://"):
        raise ValueError("Only HTTP proxies supported")

    auth, host_port = proxy[7:].split("@", 1)
    username, password = auth.split(":", 1)
    host, port = host_port.split(":", 1)
    port = int(port)

    # --- Create extension ---
    ext_path = Path(extension_dir or tempfile.mkdtemp(prefix="proxy_ext_"))

    manifest = {
        "manifest_version": 3,
        "name": "Proxy Auth",
        "version": "1.0",
        "permissions": ["proxy", "webRequest", "webRequestAuth"],
        "host_permissions": ["<all_urls>"],
        "background": {"service_worker": "background.js"},
    }
    (ext_path / "manifest.json").write_text(json.dumps(manifest, indent=2))

    bg_js = f"""
chrome.proxy.settings.set({{
  value: {{
    mode: "fixed_servers",
    rules: {{ singleProxy: {{ scheme: "http", host: "{host}", port: {port} }} }}
  }},
  scope: "regular"
}}, () => {{}});

chrome.webRequest.onAuthRequired.addListener(
  () => ({{
    authCredentials: {{ username: "{username}", password: "{password}" }}
  }}),
  {{ urls: ["<all_urls>"] }},
  ["blocking"]
);
"""
    (ext_path / "background.js").write_text(bg_js)

    # --- Pack .crx ---
    crx_path = ext_path.with_suffix(".crx")
    with zipfile.ZipFile(crx_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ext_path.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(ext_path.parent))

    # --- Restart driver with extension ---
    # Get options before quitting (if available)
    original_headless = None
    if options is None:
        # Try to get options from driver before quitting
        if hasattr(driver, 'options') and driver.options is not None:
            if hasattr(driver.options, "headless"):
                original_headless = driver.options.headless
    
    await driver.quit()

    # Reuse original options or create new ones
    if options is None:
        new_opts = Options()
        if original_headless is not None:
            new_opts.headless = original_headless
    else:
        new_opts = options

    new_opts.add_argument(f"--load-extension={ext_path}")
    new_opts.add_argument(f"--disable-extensions-except={ext_path}")
    new_opts.add_argument("--no-first-run")

    new_driver = await Chrome(options=new_opts)
    return str(crx_path), new_driver