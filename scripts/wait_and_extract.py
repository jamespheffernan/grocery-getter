#!/usr/bin/env python3
"""Wait for page to fully load and extract products."""

import sys
from pathlib import Path
import time

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager

def main():
    print("\nWaiting for full page load...\n")

    with PlaywrightManager(headless=False) as pm:
        browser, context, page = pm.create_context(store_name="ocado")

        # Navigate to Ocado
        print("1. Navigating to Ocado...")
        page.goto("https://www.ocado.com", wait_until="load")
        time.sleep(3)

        # Search
        print("2. Searching for 'oat milk'...")
        search_box = page.wait_for_selector('header input[type="text"]', state="visible", timeout=10000)
        search_box.fill("oat milk")
        search_box.press("Enter")

        # Wait longer for results
        print("3. Waiting for search results to load (10 seconds)...")
        time.sleep(10)  # Give it plenty of time

        # Check what's on the page
        print("\n4. Analyzing page content...")

        # Count different types of elements
        img_count = len(page.query_selector_all('img'))
        link_count = len(page.query_selector_all('a'))
        button_count = len(page.query_selector_all('button'))
        h1_count = len(page.query_selector_all('h1'))
        h2_count = len(page.query_selector_all('h2'))
        h3_count = len(page.query_selector_all('h3'))
        h4_count = len(page.query_selector_all('h4'))

        print(f"   Images: {img_count}")
        print(f"   Links: {link_count}")
        print(f"   Buttons: {button_count}")
        print(f"   H1: {h1_count}, H2: {h2_count}, H3: {h3_count}, H4: {h4_count}")

        # Get all h4 text
        if h4_count > 0:
            print(f"\n5. First 10 H4 elements:")
            h4_elements = page.query_selector_all('h4')
            for i, h4 in enumerate(h4_elements[:10], 1):
                text = h4.inner_text().strip()
                if text:
                    print(f"   {i}. {text[:80]}")

        # Search for text containing product names from screenshot
        print("\n6. Looking for specific product names from screenshot...")
        content = page.content()
        products_to_find = ["Oatly", "Mona", "Califia", "Long Life Milk"]

        for product in products_to_find:
            if product.lower() in content.lower():
                print(f"   ✓ Found '{product}' in page content")
            else:
                print(f"   ✗ '{product}' not found")

        # Try to locate elements with "Oatly" text
        print("\n7. Trying to locate 'Oatly' in visible elements...")
        try:
            oatly_elements = page.get_by_text("Oatly", exact=False).all()
            print(f"   Found {len(oatly_elements)} elements with 'Oatly' text")
            if len(oatly_elements) > 0:
                for i, el in enumerate(oatly_elements[:3], 1):
                    try:
                        text = el.inner_text()[:100]
                        print(f"   {i}. {text}")
                    except:
                        pass
        except Exception as e:
            print(f"   Error: {e}")

        print("\n" + "="*60)
        print("Keep browser open for manual inspection...")
        print("Press Ctrl+C to close when done")
        print("="*60)

        # Keep browser open for manual inspection
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nClosing...")


if __name__ == "__main__":
    main()
