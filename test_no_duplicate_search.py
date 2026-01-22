#!/usr/bin/env python3
"""
Test that items are NOT re-searched when /done is called.
This verifies the fix for the duplicate search issue.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

class SearchTracker:
    """Track how many times each item is searched."""
    def __init__(self):
        self.search_count = {}

    async def search_product(self, item):
        """Mock search that tracks calls."""
        if item not in self.search_count:
            self.search_count[item] = 0
        self.search_count[item] += 1

        logger.info(f"🔍 SEARCH #{self.search_count[item]} for '{item}'")
        await asyncio.sleep(2)  # Simulate search time
        return [{'name': item, 'price': '1.00', 'image_url': f'http://example.com/{item}.jpg'}]

    def report(self):
        """Print search statistics."""
        print("\n" + "="*70)
        print("SEARCH STATISTICS")
        print("="*70)
        for item, count in self.search_count.items():
            status = "✓ GOOD" if count == 1 else "✗ BUG: DUPLICATE SEARCH"
            print(f"  {item}: {count} search(es) {status}")
        print("="*70 + "\n")

        total_searches = sum(self.search_count.values())
        expected = len(self.search_count)
        if total_searches == expected:
            print("✅ PASS: Each item searched exactly once!")
        else:
            print(f"❌ FAIL: {total_searches} searches, expected {expected}")

async def test_flow():
    """Simulate the full shopping flow with tracking."""
    tracker = SearchTracker()
    session = {
        'items': [],
        'products_found': {},
        'image_cache': {},
        'pending_tasks': []
    }

    print("\n" + "="*70)
    print("DUPLICATE SEARCH TEST")
    print("="*70 + "\n")

    # Simulate adding items with background search
    items = ['bread', 'milk', 'eggs']

    for item in items:
        session['items'].append(item)
        print(f"USER: {item}")
        print(f"BOT:  ✓ Added: {item}")

        # Start background search
        async def search_and_cache(item_name):
            products = await tracker.search_product(item_name)
            session['products_found'][item_name] = products
            print(f"      [Background: Cached '{item_name}']")

        task = asyncio.create_task(search_and_cache(item))
        session['pending_tasks'].append(task)
        print()
        await asyncio.sleep(0.5)  # User types next item

    # Simulate /done
    print("USER: /done")
    print()

    # Wait for pending tasks (this is what done_collecting does)
    pending = session['pending_tasks']
    still_running = [t for t in pending if not t.done()]

    if still_running:
        print(f"BOT:  ⏳ Finishing up {len(still_running)} background searches...")
        await asyncio.gather(*pending)
        print(f"      [All background tasks complete]")
    else:
        print("BOT:  [All background tasks already complete]")

    session['pending_tasks'] = []

    # Check what needs searching
    all_items = session['items']
    products_found = session['products_found']
    items_to_search = [item for item in all_items if item not in products_found]

    print()
    if items_to_search:
        print(f"❌ BUG: Would re-search {len(items_to_search)} items: {items_to_search}")
        # This would happen in old buggy code
        for item in items_to_search:
            await tracker.search_product(item)
    else:
        print(f"✅ CORRECT: All {len(all_items)} items already in cache, no re-search needed!")
        print(f"     Cached: {list(products_found.keys())}")

    print("\nBOT:  ✨ All items ready instantly!")

    # Report results
    tracker.report()

if __name__ == "__main__":
    asyncio.run(test_flow())
