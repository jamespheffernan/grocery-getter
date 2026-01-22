#!/usr/bin/env python3
"""Debug script to see what's on the page after search."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    print("\n" + "="*60)
    print("DEBUG: Ocado Search Page Analysis")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found.")
            return

        print("✓ Loading Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        # Navigate to homepage
        print("\n1. Navigating to Ocado...")
        page.goto("https://www.ocado.com", wait_until="domcontentloaded")
        pm.human_delay(2000, 3000)
        page.wait_for_load_state("networkidle", timeout=10000)

        # Find search box
        print("\n2. Finding search box...")
        search_box = page.wait_for_selector('header input[type="text"]', state="visible", timeout=5000)
        print(f"   ✓ Found search box")

        # Search for oat milk
        print("\n3. Searching for 'oat milk'...")
        search_box.fill("oat milk")
        pm.human_delay(500, 1000)
        search_box.press("Enter")
        pm.human_delay(3000, 4000)

        # Wait for results
        page.wait_for_load_state("networkidle", timeout=10000)

        # Take screenshot
        screenshot_path = Path("data/debug_search_results.png")
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(screenshot_path))
        print(f"\n4. Screenshot saved to: {screenshot_path}")

        # Get page URL
        print(f"\n5. Current URL: {page.url}")

        # Try to find products with various selectors
        print("\n6. Looking for product elements...")

        test_selectors = [
            'li[data-test="product-tile"]',
            'article[data-test="product-tile"]',
            '.fop-item',
            '[data-test="product-tile"]',
            '.product-tile',
            '[class*="product"]',
            'article',
            'li[class*="product"]',
        ]

        for selector in test_selectors:
            try:
                elements = page.query_selector_all(selector)
                if elements and len(elements) > 0:
                    print(f"   ✓ Found {len(elements)} elements with selector: {selector}")

                    # Try to extract some info from first element
                    if len(elements) > 0:
                        first = elements[0]
                        html = first.inner_html()[:200]
                        print(f"     First element HTML (truncated): {html}...")
                else:
                    print(f"   ✗ No elements found for: {selector}")
            except Exception as e:
                print(f"   ✗ Error with {selector}: {e}")

        # Get page content for analysis
        print("\n7. Checking page content...")
        page_content = page.content()
        if "oat milk" in page_content.lower():
            print("   ✓ Page contains 'oat milk' text")
        if "product" in page_content.lower():
            print("   ✓ Page contains 'product' text")

        # Check for common Ocado class patterns
        if 'fops-shelf' in page_content:
            print("   ✓ Found 'fops-shelf' (Ocado shelf container)")
        if 'fop-item' in page_content:
            print("   ✓ Found 'fop-item' (Ocado product items)")

        print("\n" + "="*60)
        print("DEBUG COMPLETE")
        print("="*60)
        print("\nCheck the screenshot and logs above to diagnose the issue.")
        print("Browser will stay open for 30 seconds so you can inspect...")

        import time
        time.sleep(30)


if __name__ == "__main__":
    main()
