import asyncio
import subprocess
import time
import sys
from pathlib import Path
from playwright.async_api import async_playwright

PORT = 8766
URL_BASE = f"http://127.0.0.1:{PORT}"

async def main():
    # Start server
    proc = subprocess.Popen(
        [sys.executable, "main.py", "--dashboard", "--port", str(PORT)],
        cwd=str(Path(__file__).resolve().parent.parent)
    )
    time.sleep(2.5)
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 900})
            page = await context.new_page()
            
            # Onboarding before
            await page.goto(f"{URL_BASE}/onboarding", wait_until="networkidle")
            await page.screenshot(path="docs/ui_audit/onboarding_before.png", full_page=True)
            print("Captured onboarding_before.png")
            
            # Manual before
            await page.goto(f"{URL_BASE}/dashboard/manual", wait_until="networkidle")
            await page.screenshot(path="docs/ui_audit/manual_before.png", full_page=True)
            print("Captured manual_before.png")
            
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
