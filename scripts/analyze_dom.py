#!/usr/bin/env python3
"""Analyze the actual DOM structure of search results."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager

def main():
    print("\nAnalyzing Ocado search results DOM structure...\n")

    with PlaywrightManager(headless=False) as pm:
        browser, context, page = pm.create_context(store_name="ocado")

        # Navigate and search
        page.goto("https://www.ocado.com", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")

        search_box = page.wait_for_selector('header input[type="text"]', state="visible")
        search_box.fill("oat milk")
        search_box.press("Enter")
        page.wait_for_load_state("networkidle")

        # Look for the actual product containers
        # Try to find elements with "Add" buttons (those are definitely products)
        print("Looking for 'Add' buttons...")
        add_buttons = page.query_selector_all('button:has-text("Add")')
        print(f"Found {len(add_buttons)} 'Add' buttons\n")

        if add_buttons and len(add_buttons) > 0:
            # Get the parent containers of these buttons
            print("Analyzing first 3 product containers:\n")
            for i, button in enumerate(add_buttons[:3]):
                print(f"--- Product {i+1} ---")

                # Get the parent container (likely the product tile)
                # Try different parent levels
                for level in range(1, 6):
                    try:
                        parent_selector = " > ".join([".."] * level)
                        container = button.evaluate(f"el => el{''.join(['.parentElement' for _ in range(level)])}")

                        # Look for product name
                        name_elem = button.evaluate(f"""
                            el => {{
                                const container = el{''.join(['.parentElement' for _ in range(level)])};
                                const h4 = container.querySelector('h4');
                                const h3 = container.querySelector('h3');
                                const heading = h4 || h3;
                                return heading ? heading.textContent : null;
                            }}
                        """)

                        # Look for price
                        price_elem = button.evaluate(f"""
                            el => {{
                                const container = el{''.join(['.parentElement' for _ in range(level)])};
                                const price = container.querySelector('[class*="price"]');
                                return price ? price.textContent : null;
                            }}
                        """)

                        if name_elem and price_elem:
                            print(f"  Level {level} (GOOD MATCH):")
                            print(f"    Name: {name_elem.strip()}")
                            print(f"    Price: {price_elem.strip()}")

                            # Get container classes
                            classes = button.evaluate(f"""
                                el => {{
                                    const container = el{''.join(['.parentElement' for _ in range(level)])};
                                    return container.className;
                                }}
                            """)
                            print(f"    Container classes: {classes[:100] if classes else 'N/A'}...")
                            break
                    except Exception as e:
                        continue

                print()

        print("\n" + "="*60)
        print("Analysis complete. Browser will close in 10 seconds...")
        import time
        time.sleep(10)


if __name__ == "__main__":
    main()
