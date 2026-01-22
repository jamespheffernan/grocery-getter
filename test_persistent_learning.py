#!/usr/bin/env python3
"""Test that selector learning persists across sessions."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

print("\n" + "="*70)
print("PERSISTENT LEARNING TEST")
print("="*70 + "\n")

# Delete cache file to start fresh
cache_file = Path("data/sessions/ocado_selector_cache.json")
if cache_file.exists():
    cache_file.unlink()
    print("✓ Cleared cache file to start fresh\n")

# SESSION 1: First time - should learn
print("SESSION 1: First search (learning)")
print("-" * 70)
with PlaywrightManager(headless=True) as pm:
    browser, context, page = pm.create_context(store_name='ocado')
    ocado = OcadoStore(pm)

    print(f"Initial learned selector: {ocado._last_successful_search_selector}")

    products = ocado.search_product(page, 'bread', max_results=2)
    print(f"Found {len(products)} products")
    print(f"Learned selector: {ocado._last_successful_search_selector}")

print("\n" + "="*70)
print("SESSION 2: New session (should load from cache)")
print("-" * 70)

# SESSION 2: Second session - should load cached selector
with PlaywrightManager(headless=True) as pm:
    browser, context, page = pm.create_context(store_name='ocado')
    ocado_new = OcadoStore(pm)

    print(f"Initial learned selector (from cache): {ocado_new._last_successful_search_selector}")

    products = ocado_new.search_product(page, 'milk', max_results=2)
    print(f"Found {len(products)} products")

print("\n" + "="*70)
print("TEST COMPLETE")
print("="*70)
print("\nExpected behavior:")
print("- Session 1: Tries multiple selectors, learns one, saves to cache")
print("- Session 2: Loads selector from cache, uses it immediately")
print("- Session 2 should show '✓ Last successful selector worked again!'")
