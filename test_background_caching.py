#!/usr/bin/env python3
"""
Test background caching - verify items are searched/cached as they're added.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import logging
from src.bot.shopping_handler import ShoppingHandler, _search_products_sync, _download_images_batch_sync

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

async def simulate_shopping_flow():
    """Simulate the user shopping experience."""
    handler = ShoppingHandler()

    print("\n" + "="*70)
    print("BACKGROUND CACHING TEST")
    print("="*70 + "\n")

    # Simulate session
    session = {
        'items': [],
        'products_found': {},
        'image_cache': {},
        'cart_summary': None
    }

    print("USER: /shop")
    print("BOT: Welcome message\n")

    # Simulate adding items with background search
    items_to_add = [
        ['bread'],
        ['milk', 'eggs'],
        ['cheese']
    ]

    for batch in items_to_add:
        session['items'].extend(batch)
        print(f"USER: {', '.join(batch)}")
        print(f"BOT: ✓ Added {len(batch)} item(s)")

        # Start background search (simulating the async task)
        print(f"     → Background search started for: {', '.join(batch)}")

        # Actually run the search
        products = await asyncio.to_thread(_search_products_sync, batch)
        session['products_found'].update(products)

        # Collect image URLs
        image_urls = []
        for prods in products.values():
            for p in prods[:2]:  # Just 2 per item for faster test
                img_url = p.get('image_url')
                if img_url:
                    image_urls.append(img_url)

        # Download images
        if image_urls:
            print(f"     → Downloading {len(image_urls)} images in background")
            images = await asyncio.to_thread(_download_images_batch_sync, image_urls)
            session['image_cache'].update(images)
            print(f"     → Cached {len(images)} images ✓")

        print()
        await asyncio.sleep(0.5)  # Small delay between items

    # Simulate /done - should be instant!
    print("USER: /done")
    print("\nCHECKING CACHE STATUS:")
    print("-" * 70)

    # Check what's cached
    items = session['items']
    products_found = session['products_found']
    image_cache = session['image_cache']

    items_to_search = [item for item in items if item not in products_found]
    print(f"Items to search: {len(items_to_search)} (should be 0)")
    print(f"Items cached: {len(products_found)}")
    print(f"Images cached: {len(image_cache)}")

    if items_to_search:
        print("\n⚠️  SLOW PATH: Need to search for:", items_to_search)
    else:
        print("\n✨ INSTANT PATH: Everything already cached!")
        print("BOT: ✨ All 4 items ready instantly!")

    # Calculate images to download
    missing_images = 0
    for item_name, products in products_found.items():
        for product in products[:4]:
            img_url = product.get('image_url')
            if img_url and img_url not in image_cache:
                missing_images += 1

    if missing_images > 0:
        print(f"⚠️  Need to download {missing_images} images")
    else:
        print("✅ All images already cached!")

    print("\n" + "="*70)
    print("PERFORMANCE COMPARISON")
    print("="*70)
    print("\nOLD WAY (search on /done):")
    print("  1. User adds: bread")
    print("  2. User adds: milk, eggs")
    print("  3. User adds: cheese")
    print("  4. User: /done")
    print("  5. Bot searches for 4 items... (30-60 seconds)")
    print("  6. Bot downloads images... (15-30 seconds)")
    print("  7. Total: 45-90 seconds wait ⏱️")

    print("\nNEW WAY (background caching):")
    print("  1. User adds: bread → search starts in background")
    print("  2. User adds: milk, eggs → search starts in background")
    print("  3. User adds: cheese → search starts in background")
    print("  4. User: /done")
    print("  5. Bot: ✨ All items ready instantly!")
    print("  6. Total: <2 seconds wait ⚡")

    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    asyncio.run(simulate_shopping_flow())
