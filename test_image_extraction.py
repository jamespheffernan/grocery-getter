#!/usr/bin/env python3
"""
Test script to check Ocado image extraction.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_search():
    """Test searching for a product and check images."""

    logger.info("Starting image extraction test...")

    # Search for a simple product
    test_product = "bread"

    with PlaywrightManager(headless=False) as pm:
        browser, context, page = pm.create_context(store_name="ocado")
        ocado = OcadoStore(pm)

        logger.info(f"Searching for: {test_product}")
        products = ocado.search_product(page, test_product, max_results=4)

        logger.info(f"\n{'='*60}")
        logger.info(f"SEARCH RESULTS FOR: {test_product}")
        logger.info(f"{'='*60}\n")

        if products:
            for i, product in enumerate(products, 1):
                logger.info(f"Product {i}:")
                logger.info(f"  Name: {product['name']}")
                logger.info(f"  Price: £{product['price']}")
                logger.info(f"  Product ID: {product.get('product_id', 'N/A')}")
                logger.info(f"  Image URL: {product.get('image_url', 'None')}")

                if product.get('image_url'):
                    logger.info(f"  ✓ Image found!")
                else:
                    logger.info(f"  ✗ No image")
                logger.info("")
        else:
            logger.error("No products found!")

        logger.info(f"\n{'='*60}")
        logger.info("Debug files saved to:")
        logger.info("  HTML: /tmp/ocado_search_debug.html")
        logger.info("  Screenshot: /tmp/ocado_search_debug.png")
        logger.info(f"{'='*60}\n")

        # Keep browser open for inspection
        input("Press Enter to close browser and exit...")

if __name__ == "__main__":
    test_search()
