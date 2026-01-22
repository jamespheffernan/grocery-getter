#!/usr/bin/env python3
"""Find actual product elements on the page."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager

def main():
    print("\nFinding products on Ocado search results...\n")

    with PlaywrightManager(headless=False) as pm:
        browser, context, page = pm.create_context(store_name="ocado")

        # Navigate and search
        page.goto("https://www.ocado.com", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")

        search_box = page.wait_for_selector('header input[type="text"]', state="visible")
        search_box.fill("oat milk")
        search_box.press("Enter")
        page.wait_for_load_state("networkidle")

        # The products in the screenshot have images, prices starting with £, and titles
        # Let's find all elements that contain a price (£)
        print("Strategy 1: Find elements with price text (£)...")

        # Use JavaScript to find all elements containing £
        products_with_prices = page.evaluate("""
            () => {
                const allElements = document.querySelectorAll('*');
                const productsData = [];
                const seen = new Set();

                for (const el of allElements) {
                    const text = el.textContent || '';
                    if (text.includes('£') && text.length < 500) {
                        // Look for parent container that might be a product
                        let container = el;
                        for (let i = 0; i < 5; i++) {
                            if (!container.parentElement) break;
                            container = container.parentElement;

                            // Check if this container has image + price + looks like a product
                            const hasImage = container.querySelector('img') !== null;
                            const hasPrice = container.textContent.includes('£');
                            const hasTitle = container.querySelector('h1, h2, h3, h4, h5, h6') !== null;

                            if (hasImage && hasPrice && hasTitle) {
                                const containerHTML = container.outerHTML.substring(0, 200);
                                const id = containerHTML;

                                if (!seen.has(id)) {
                                    seen.add(id);

                                    // Extract details
                                    const titleEl = container.querySelector('h1, h2, h3, h4, h5, h6');
                                    const imgEl = container.querySelector('img');

                                    productsData.push({
                                        title: titleEl ? titleEl.textContent.trim() : 'N/A',
                                        price: text.match(/£[0-9.]+/)?.[0] || 'N/A',
                                        hasImage: hasImage,
                                        tagName: container.tagName,
                                        className: container.className.substring(0, 50)
                                    });
                                }
                                break;
                            }
                        }
                    }
                }
                return productsData.slice(0, 5);
            }
        """)

        print(f"Found {len(products_with_prices)} potential products:\n")
        for i, product in enumerate(products_with_prices, 1):
            print(f"{i}. {product['title']}")
            print(f"   Price: {product['price']}")
            print(f"   Tag: {product['tagName']}, Classes: {product['className']}")
            print()

        # Strategy 2: Look for a common grid container
        print("\nStrategy 2: Looking for product grid/list containers...")

        grid_selectors = [
            '[class*="fops-shelf"]',
            '[class*="product-list"]',
            '[class*="search-results"]',
            '[class*="results"]',
            'main [class*="grid"]',
            'main > div > div > div'  # Generic nested divs in main content
        ]

        for selector in grid_selectors:
            try:
                elements = page.query_selector_all(selector)
                if elements and len(elements) > 0:
                    print(f"  ✓ Found {len(elements)} elements with: {selector}")

                    # Check first one
                    if elements:
                        first = elements[0]
                        children = page.evaluate("el => el.children.length", first)
                        print(f"    First element has {children} children")
            except:
                pass

        print("\n" + "="*60)
        print("Browser will close in 15 seconds...")
        import time
        time.sleep(15)


if __name__ == "__main__":
    main()
