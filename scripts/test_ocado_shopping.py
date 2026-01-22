#!/usr/bin/env python3
"""
Test script to demonstrate Ocado shopping automation.
This will search for products, add them to cart, and show checkout options.
"""

import sys
from pathlib import Path

# Add project root to path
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


def demo_product_search():
    """Demo: Search for products on Ocado."""
    print("\n" + "="*60)
    print("DEMO: Product Search")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found. Run setup_auth.py first.")
            return

        print("Loading Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        # Create Ocado store instance
        ocado = OcadoStore(pm)

        # Search for a product
        product_name = input("\nWhat product would you like to search for? (e.g., 'oat milk'): ").strip()

        if not product_name:
            product_name = "oat milk"
            print(f"Using default: {product_name}")

        products = ocado.search_product(page, product_name, max_results=5)

        if products:
            print(f"\n✅ Found {len(products)} results:")
            for i, product in enumerate(products, 1):
                print(f"{i}. {product['name']}")
                print(f"   Price: £{product['price']}")
                print(f"   ID: {product['product_id']}")
                print()
        else:
            print(f"\n❌ No products found for '{product_name}'")

        input("\nPress ENTER to close browser...")


def demo_add_to_cart():
    """Demo: Search and add products to cart."""
    print("\n" + "="*60)
    print("DEMO: Add Products to Cart")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found. Run setup_auth.py first.")
            return

        print("Loading Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        # Create Ocado store instance
        ocado = OcadoStore(pm)

        # Get products to add
        print("\nLet's add some products to your cart.")
        print("Enter product names one at a time (press ENTER with empty input to finish)\n")

        shopping_list = []
        while True:
            product = input(f"Product #{len(shopping_list) + 1} (or ENTER to finish): ").strip()
            if not product:
                break
            shopping_list.append(product)

        if not shopping_list:
            print("\nNo products entered. Using default list:")
            shopping_list = ["oat milk", "eggs"]
            for item in shopping_list:
                print(f"  - {item}")

        print(f"\n{'='*60}")
        print(f"Adding {len(shopping_list)} products to cart...")
        print(f"{'='*60}\n")

        # Add each product to cart
        added = 0
        failed = 0
        for product in shopping_list:
            success = ocado.add_to_cart(page, product)
            if success:
                added += 1
                print(f"✅ Added: {product}")
            else:
                failed += 1
                print(f"❌ Failed: {product}")

        print(f"\n{'='*60}")
        print(f"Results: {added} added, {failed} failed")
        print(f"{'='*60}\n")

        # View cart summary
        print("Fetching cart summary...")
        cart = ocado.view_cart(page)

        print(f"\n📦 Cart Summary:")
        print(f"Items in cart: {len(cart['items'])}")
        if cart['items']:
            for item in cart['items']:
                print(f"  • {item['name']} - {item['price']} (qty: {item['quantity']})")
        if cart['subtotal']:
            print(f"\nSubtotal: {cart['subtotal']}")
        if cart['total']:
            print(f"Total: {cart['total']}")

        input("\nPress ENTER to close browser...")


def demo_full_checkout():
    """Demo: Full shopping flow from search to checkout (DRY RUN)."""
    print("\n" + "="*60)
    print("DEMO: Full Shopping Flow (DRY RUN)")
    print("="*60 + "\n")

    print("⚠️  This will add items to your REAL Ocado cart.")
    print("However, it will NOT place the order (dry run mode).\n")

    response = input("Continue? (y/n): ").strip().lower()
    if response != 'y':
        print("Cancelled.")
        return

    with PlaywrightManager(headless=False) as pm:
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found. Run setup_auth.py first.")
            return

        print("\nLoading Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        # Create Ocado store instance
        ocado = OcadoStore(pm)

        # Sample shopping list
        shopping_list = {
            "oat milk": 1,
            "eggs": 2,
            "sourdough bread": 1
        }

        print("\n📝 Shopping List:")
        for item, qty in shopping_list.items():
            print(f"  • {item} (qty: {qty})")

        print(f"\n{'='*60}")
        print("Step 1: Adding products to cart")
        print(f"{'='*60}\n")

        # Add products to cart
        for product_name, quantity in shopping_list.items():
            print(f"Adding: {product_name} (qty: {quantity})...")
            success = ocado.add_to_cart(page, product_name, quantity)
            if success:
                print(f"  ✅ Added")
            else:
                print(f"  ❌ Failed")
            print()

        print(f"{'='*60}")
        print("Step 2: Viewing cart")
        print(f"{'='*60}\n")

        # View cart
        cart = ocado.view_cart(page)
        print(f"Items in cart: {len(cart['items'])}")
        if cart['items']:
            for item in cart['items']:
                print(f"  • {item['name']} - {item['price']} (qty: {item['quantity']})")
        if cart['total']:
            print(f"\nTotal: {cart['total']}")

        print(f"\n{'='*60}")
        print("Step 3: Checking delivery slots")
        print(f"{'='*60}\n")

        # Get delivery slots
        slots = ocado.get_delivery_slots(page)
        if slots:
            print(f"Found {len(slots)} delivery slots:")
            for i, slot in enumerate(slots[:3], 1):
                print(f"{i}. {slot['date']} {slot['time']} - {slot['price']}")
        else:
            print("Could not fetch delivery slots (this is expected - UI detection is tricky)")

        print(f"\n{'='*60}")
        print("Step 4: Simulating checkout (DRY RUN)")
        print(f"{'='*60}\n")

        # Attempt to place order (dry run)
        result = ocado.place_order(page, dry_run=True)

        if result['success']:
            print(f"✅ {result['message']}")
        else:
            print(f"❌ {result['message']}")

        print(f"\n{'='*60}")
        print("Step 5: Clean up (clearing cart)")
        print(f"{'='*60}\n")

        response = input("Do you want to clear the cart? (y/n): ").strip().lower()
        if response == 'y':
            cleared = ocado.clear_cart(page)
            if cleared:
                print("✅ Cart cleared")
            else:
                print("⚠️  Could not clear cart automatically - please clear manually if needed")
        else:
            print("Leaving items in cart")

        print("\n" + "="*60)
        print("DEMO COMPLETE")
        print("="*60)
        print("\nNext steps:")
        print("  1. Review the cart on Ocado")
        print("  2. Clear manually if needed")
        print("  3. Integrate this into the Telegram bot\n")

        input("Press ENTER to close browser...")


def main():
    """Main menu for Ocado shopping demos."""
    print("\n" + "="*60)
    print("OCADO SHOPPING AUTOMATION - TEST DEMOS")
    print("="*60)
    print("\nAvailable demos:")
    print("  1. Product search demo")
    print("  2. Add to cart demo")
    print("  3. Full checkout flow (DRY RUN)")
    print("  0. Exit")

    while True:
        print()
        choice = input("Select a demo (0-3): ").strip()

        if choice == '1':
            demo_product_search()
        elif choice == '2':
            demo_add_to_cart()
        elif choice == '3':
            demo_full_checkout()
        elif choice == '0':
            print("\nExiting. Happy shopping! 🛒")
            break
        else:
            print("Invalid choice. Please enter 0-3.")


if __name__ == "__main__":
    main()
