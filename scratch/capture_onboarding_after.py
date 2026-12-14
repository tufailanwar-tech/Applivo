import asyncio
import subprocess
import time
import sys
import urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

PORT = 8785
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

async def main():
    root = Path(__file__).resolve().parent.parent
    proc = subprocess.Popen(
        [sys.executable, "main.py", "--dashboard", "--port", str(PORT)],
        cwd=str(root)
    )
    
    ready = wait_for_server(f"{URL_BASE}/onboarding/choice", timeout=12)
    if not ready:
        print("Server failed to start in time.")
        proc.terminate()
        return
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1280, "height": 900})
            page = await context.new_page()
            
            # 1. Onboarding Choice page
            await page.goto(f"{URL_BASE}/onboarding/choice", wait_until="networkidle")
            await page.screenshot(path="docs/ui_audit/onboarding_choice_after.png", full_page=True)
            print("Captured docs/ui_audit/onboarding_choice_after.png")

            # 2. Onboarding Main page (with progress bar, country/location selector, clean workmode chips)
            await page.goto(f"{URL_BASE}/onboarding", wait_until="networkidle")
            
            country_input = await page.query_selector("#country")
            location_input = await page.query_selector("#location")
            stepper = await page.query_selector(".onboarding-stepper-wrap")
            
            print(f"Country input present: {country_input is not None}")
            print(f"Location input present: {location_input is not None}")
            print(f"Stepper present: {stepper is not None}")
            
            await page.screenshot(path="docs/ui_audit/onboarding_after.png", full_page=True)
            print("Captured docs/ui_audit/onboarding_after.png")
            
            # 3. Mobile Viewport (375x812)
            await page.set_viewport_size({"width": 375, "height": 812})
            await page.screenshot(path="docs/ui_audit/onboarding_after_mobile.png", full_page=True)
            print("Captured docs/ui_audit/onboarding_after_mobile.png")
            
            # 4. Trigger accessible error summary block
            await page.set_viewport_size({"width": 1280, "height": 900})
            await page.fill("#first_name", "")
            await page.click("#submit-btn")
            await page.wait_for_timeout(600)
            
            error_summary = await page.query_selector("#form-error-summary")
            is_visible = await error_summary.is_visible() if error_summary else False
            print(f"Error summary visible on failed submit: {is_visible}")
            
            await page.screenshot(path="docs/ui_audit/onboarding_after_error.png", full_page=True)
            print("Captured docs/ui_audit/onboarding_after_error.png")
            
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
