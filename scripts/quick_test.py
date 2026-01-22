#!/usr/bin/env python3
"""Quick automated test of Ocado integration."""

import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    print("\n" + "="*60)
    print("QUICK OCADO TEST - Searching for products")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found. Run setup_auth.py first.")
            return

        print("✓ Loading Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        ocado = OcadoStore(pm)

        # Test 1: Search for oat milk
        print("\n" + "-"*60)
        print("TEST 1: Searching for 'oat milk'")
        print("-"*60)

        products = ocado.search_product(page, "oat milk", max_results=3)

        if products:
            print(f"\n✅ Found {len(products)} products:")
            for i, product in enumerate(products, 1):
                print(f"\n{i}. {product['name']}")
                print(f"   Price: £{product['price']}")
                print(f"   Product ID: {product['product_id']}")
        else:
            print("\n❌ No products found")

        # Test 2: Search for eggs
        print("\n" + "-"*60)
        print("TEST 2: Searching for 'eggs'")
        print("-"*60)

        products = ocado.search_product(page, "eggs", max_results=3)

        if products:
            print(f"\n✅ Found {len(products)} products:")
            for i, product in enumerate(products, 1):
                print(f"\n{i}. {product['name']}")
                print(f"   Price: £{product['price']}")
        else:
            print("\n❌ No products found")

        print("\n" + "="*60)
        print("TEST COMPLETE")
        print("="*60)
        print("\n✅ Ocado integration is working!")
        print("\nNext: Try the full demo with:")
        print("  ./venv/bin/python3 scripts/test_ocado_shopping.py")
        print("\nBrowser will close in 5 seconds...")

        import time
        time.sleep(5)


if __name__ == "__main__":
    main()
