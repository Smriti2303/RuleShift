"""Capture genuine UI screenshots from the running local application."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8513"
PAGES = ['overview', 'documents', 'dependencies']
EXPECTED_KPIS = ['16', '7', '8', '1']

def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "APP_DATA_DIR": tmp}
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8513"], cwd=ROOT, env=env)
        try:
            for _ in range(100):
                try:
                    if httpx.get(URL + "/api/health", timeout=1).is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("App did not start")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.goto(URL, wait_until="networkidle")
                page.wait_for_function("document.querySelectorAll('#kpis .kpi-num').length === 4")
                assert page.locator("#kpis .kpi-num").all_inner_texts() == EXPECTED_KPIS
                assert page.locator("#message").is_hidden()
                target = ROOT / "docs" / "screenshots"
                target.mkdir(parents=True, exist_ok=True)
                for screen in PAGES:
                    page.locator(f'[data-page="{screen}"]').click()
                    page.wait_for_selector(f"section#{screen}.visible")
                    page.screenshot(path=str(target / f"{screen}.png"), full_page=True, animations="disabled")
                page.set_viewport_size({"width": 390, "height": 844})
                page.locator('[data-page="overview"]').click()
                page.wait_for_selector("#overview.visible")
                page.screenshot(path=str(target / "mobile.png"), full_page=True, animations="disabled")
                assert not errors, errors
                browser.close()
        finally:
            proc.terminate()
            proc.wait(timeout=10)

if __name__ == "__main__":
    main()
