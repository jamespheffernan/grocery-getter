#!/usr/bin/env python3
"""Test selector learning - verify it remembers and reuses successful selectors."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

with PlaywrightManager(headless=True) as pm:
    browser, context, page = pm.create_context(store_name='ocado')
    ocado = OcadoStore(pm)

    print("\n" + "="*70)
    print("SELECTOR LEARNING TEST")
    print("="*70 + "\n")

    # First search - should try multiple selectors
    print("SEARCH 1: bread")
    print("-" * 40)
    products1 = ocado.search_product(page, 'bread', max_results=2)
    print(f"Found {len(products1)} products")
    print(f"Learned selector: {ocado._last_successful_search_selector}\n")

    # Second search - should use learned selector immediately
    print("SEARCH 2: milk")
    print("-" * 40)
    products2 = ocado.search_product(page, 'milk', max_results=2)
    print(f"Found {len(products2)} products")
    print(f"Using selector: {ocado._last_successful_search_selector}\n")

    # Third search - should still use learned selector
    print("SEARCH 3: eggs")
    print("-" * 40)
    products3 = ocado.search_product(page, 'eggs', max_results=2)
    print(f"Found {len(products3)} products")
    print(f"Using selector: {ocado._last_successful_search_selector}\n")

    print("="*70)
    print("TEST COMPLETE")
    print("="*70)
    print("\nExpected behavior:")
    print("- First search tries multiple selectors until one works")
    print("- Subsequent searches use '✓ Last successful selector worked again!'")
    print("- All searches complete successfully")
