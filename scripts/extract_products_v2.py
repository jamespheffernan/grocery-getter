#!/usr/bin/env python3
"""Extract products using a more robust approach."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager

def main():
    print("\nExtracting Ocado products...\n")

    with PlaywrightManager(headless=False) as pm:
        browser, context, page = pm.create_context(store_name="ocado")

        # Navigate and search
        print("1. Navigating to Ocado and searching for 'oat milk'...")
        page.goto("https://www.ocado.com", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")

        search_box = page.wait_for_selector('header input[type="text"]', state="visible")
        search_box.fill("oat milk")
        search_box.press("Enter")
        page.wait_for_load_state("networkidle")

        import time
        time.sleep(2)

        print("2. Page loaded. Extracting products...\n")

        # Find all product images (they're distinctive)
        # In the screenshot, each product has an image with oat milk brands
        product_images = page.query_selector_all('img[src*="media"]')
        print(f"   Found {len(product_images)} media images")

        # Filter to product images (reasonable size, not icons)
        products_data = []
        seen_titles = set()

        for img in product_images:
            try:
                # Get the image's parent containers
                # Products are usually in a card/tile structure
                container = img.evaluate("""
                    img => {
                        // Go up the tree to find a container that looks like a product
                        let el = img;
                        for (let i = 0; i < 10; i++) {
                            if (!el.parentElement) break;
                            el = el.parentElement;

                            // Check if this looks like a product container
                            const hasHeading = el.querySelector('h1, h2, h3, h4, h5, h6') !== null;
                            const text = el.textContent || '';
                            const hasPrice = text.includes('£') && text.match(/£[0-9.]+/);
                            const isReasonableSize = text.length < 500;

                            if (hasHeading && hasPrice && isReasonableSize) {
                                // Extract data
                                const heading = el.querySelector('h1, h2, h3, h4, h5, h6');
                                const title = heading ? heading.textContent.trim() : null;
                                const priceMatch = text.match(/£([0-9.]+)/);
                                const price = priceMatch ? priceMatch[1] : null;

                                // Check for button/link
                                const hasButton = el.querySelector('button') !== null || el.querySelector('a') !== null;

                                if (title && price && hasButton) {
                                    return {
                                        title: title,
                                        price: price,
                                        imgSrc: img.src,
                                        found: true
                                    };
                                }
                            }
                        }
                        return { found: false };
                    }
                """)

                if container and container.get('found') and container.get('title') not in seen_titles:
                    seen_titles.add(container.get('title'))
                    products_data.append(container)

            except Exception as e:
                continue

        print(f"   Extracted {len(products_data)} unique products:\n")

        for i, product in enumerate(products_data[:10], 1):
            print(f"{i}. {product['title']}")
            print(f"   Price: £{product['price']}")
            print()

        if len(products_data) > 0:
            print("✅ Product extraction working!")
        else:
            print("❌ No products extracted")
            print("\nLet me try a simpler approach...")

            # Fallback: Just find all h4 elements in main content
            headings = page.query_selector_all('main h4')
            print(f"\nFound {len(headings)} h4 elements in main content:")
            for i, h in enumerate(headings[:10], 1):
                text = h.inner_text()
                print(f"{i}. {text}")

        print("\n" + "="*60)
        print("Browser will close in 15 seconds...")
        time.sleep(15)


if __name__ == "__main__":
    main()
