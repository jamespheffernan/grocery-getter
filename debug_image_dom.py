#!/usr/bin/env python3
"""
Debug script to inspect the actual DOM structure of Ocado search results
to understand how images are loaded and structured.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.stores.playwright_manager import PlaywrightManager
import logging
import json

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

with PlaywrightManager(headless=False) as pm:
    browser, context, page = pm.create_context(store_name='ocado')

    logger.info("Navigating to Ocado and searching for bread...")
    page.goto("https://www.ocado.com", wait_until="domcontentloaded")
    pm.human_delay(2000, 3000)

    # Search for bread
    search_input = page.wait_for_selector('input[type="search"], input[placeholder*="Search"]', timeout=10000)
    search_input.fill('bread')
    pm.human_delay(500, 1000)
    search_input.press('Enter')

    # Wait for results and longer for images to load
    logger.info("Waiting for search results and images to load...")
    page.wait_for_selector('[data-test*="product"], [class*="product"]', timeout=10000)
    pm.human_delay(3000, 4000)  # Extra time for lazy-loaded images

    # Scroll to trigger lazy loading
    logger.info("Scrolling page to trigger lazy-loaded images...")
    page.evaluate("window.scrollBy(0, 500)")
    pm.human_delay(1000, 1500)
    page.evaluate("window.scrollBy(0, 500)")
    pm.human_delay(1000, 1500)

    # Now inspect the first product container in detail
    logger.info("\n" + "="*70)
    logger.info("INSPECTING FIRST PRODUCT DOM STRUCTURE")
    logger.info("="*70 + "\n")

    inspection_result = page.evaluate("""
        () => {
            // Find first product price element
            const priceElements = document.querySelectorAll('[data-test*="price"], [class*="price"]');
            if (priceElements.length === 0) {
                return {error: "No price elements found"};
            }

            const priceEl = priceElements[0];
            let parent = priceEl;

            // Walk up to find product container
            for (let i = 0; i < 8; i++) {
                parent = parent.parentElement;
                if (!parent) break;

                const titleEl = parent.querySelector('[class*="title"], h1, h2, h3, h4');
                if (titleEl && titleEl.textContent.length > 5) {
                    // Found product container
                    const title = titleEl.textContent.trim();

                    // Inspect ALL images in this container
                    const allImages = parent.querySelectorAll('img, picture, source');
                    const imageInfo = [];

                    allImages.forEach((elem, idx) => {
                        const info = {
                            index: idx,
                            tagName: elem.tagName,
                            src: elem.src || null,
                            srcset: elem.srcset || null,
                            'data-src': elem.dataset.src || null,
                            'data-srcset': elem.dataset.srcset || null,
                            loading: elem.loading || null,
                            alt: elem.alt || null,
                            className: elem.className || null,
                        };

                        // Check all data attributes
                        const dataAttrs = {};
                        for (let attr of elem.attributes) {
                            if (attr.name.startsWith('data-')) {
                                dataAttrs[attr.name] = attr.value;
                            }
                        }
                        info.allDataAttrs = dataAttrs;

                        imageInfo.push(info);
                    });

                    // Find product link
                    const link = parent.querySelector('a[href*="/products/"]');
                    const productLink = link ? link.href : null;

                    return {
                        title: title,
                        productLink: productLink,
                        imagesFound: imageInfo.length,
                        images: imageInfo,
                        containerHTML: parent.innerHTML.substring(0, 500)  // First 500 chars
                    };
                }
            }

            return {error: "Could not find product container"};
        }
    """)

    print("\nINSPECTION RESULTS:")
    print(json.dumps(inspection_result, indent=2))

    # Save full page HTML and screenshot
    html_content = page.content()
    with open('/tmp/ocado_search_full.html', 'w') as f:
        f.write(html_content)

    page.screenshot(path='/tmp/ocado_search_full.png', full_page=True)

    logger.info("\n" + "="*70)
    logger.info("Debug files saved:")
    logger.info("  HTML: /tmp/ocado_search_full.html")
    logger.info("  Screenshot: /tmp/ocado_search_full.png")
    logger.info("="*70)

    input("\nPress Enter to close browser...")
