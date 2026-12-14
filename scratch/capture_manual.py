import asyncio
import subprocess
import time
import sys
import urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

PORT = 8788
URL_BASE = f"http://127.0.0.1:{PORT}"

def wait_for_server(url, timeout=12):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False

async def main(mode="after"):
    root = Path(__file__).resolve().parent.parent
    proc = subprocess.Popen(
        [sys.executable, "main.py", "--dashboard", "--port", str(PORT)],
        cwd=str(root)
    )
    time.sleep(3)
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 900})
            page = await context.new_page()
            
            await page.goto(f"{URL_BASE}/dashboard/manual", wait_until="networkidle")
            
            filename = f"docs/ui_audit/manual_{mode}.png"
            await page.screenshot(path=filename, full_page=True)
            print(f"Captured {filename}", flush=True)
            
            if mode == "after":
                # Also capture mobile view
                await page.set_viewport_size({"width": 375, "height": 812})
                await page.screenshot(path="docs/ui_audit/manual_after_mobile.png", full_page=True)
                print("Captured docs/ui_audit/manual_after_mobile.png", flush=True)
            
            await browser.close()
    finally:
        try:
            proc.kill()
            proc.wait(timeout=3)
        except Exception:
            pass

if __name__ == "__main__":
    mode_arg = sys.argv[1] if len(sys.argv) > 1 else "before"
    asyncio.run(main(mode_arg))
