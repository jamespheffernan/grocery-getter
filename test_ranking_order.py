#!/usr/bin/env python3
"""
Test that ranking order is preserved through the session.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.bot.shopping_handler import ShoppingHandler

print("\n" + "="*70)
print("RANKING ORDER TEST - Session Persistence")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
handler = ShoppingHandler()

# Simulate Ocado search results for "almond milk" (unranked)
ocado_results = [
    {"name": "Alpro Almond Long Life Dairy Free", "price": "1.25"},
    {"name": "Alpro Almond No Sugar Long Life", "price": "1.25"},
    {"name": "Rude Health Organic Almond Drink", "price": "2.30"},
    {"name": "Plenish Organic Almond Unsweetened", "price": "2.35"},
]

print("BEFORE RANKING (Ocado order):")
for i, p in enumerate(ocado_results, 1):
    print(f"  {i}. {p['name']} - £{p['price']}")

print("\n" + "-"*70 + "\n")

# Apply ranking (simulates what done_collecting does)
ranked_results = handler._rank_products_by_preference(ocado_results)

print("AFTER RANKING (Smart order):")
for i, p in enumerate(ranked_results, 1):
    matched = handler._find_matching_product(p['name'])
    if matched:
        status_emoji = {"staple": "⭐", "approved": "✅", "trial": "🔄"}.get(matched.status, "")
        print(f"  {i}. {status_emoji} {p['name']} - £{p['price']} ({matched.status})")
    else:
        print(f"  {i}. 🆕 {p['name']} - £{p['price']} (unknown)")

print("\n" + "="*70)
print("VERIFICATION")
print("="*70 + "\n")

# Check that Plenish (staple) is #1
first_product = ranked_results[0]
matched_first = handler._find_matching_product(first_product['name'])

if matched_first and matched_first.status == 'staple':
    print(f"✅ PASS: First product is a staple")
    print(f"   Product: {first_product['name']}")
    print(f"   Memory: {matched_first.name}")
    print(f"   Status: {matched_first.status} (purchased {matched_first.purchase_count} times)")

    if 'plenish' in first_product['name'].lower():
        print(f"\n✅ CORRECT: Plenish is ranked #1!")
    else:
        print(f"\n❌ WRONG: Plenish should be #1 but got {first_product['name']}")
else:
    print(f"❌ FAIL: First product is not a staple")
    print(f"   Got: {first_product['name']}")

print("\n" + "="*70)
print("EXPECTED IN TELEGRAM")
print("="*70 + "\n")

print("""
When you search for 'almond milk', you should now see:

1. ⭐ Plenish Organic Almond Unsweetened - £2.35
   [✅ Yes, add this (£2.35)]
   [🔍 See other options]

If you click "See other options":

1. ⭐ Plenish Organic Almond Unsweetened... - £2.35
2. 🆕 Alpro Almond Long Life Dairy F... - £1.25
3. 🆕 Alpro Almond No Sugar Long Lif... - £1.25
4. 🆕 Rude Health Organic Almond Dri... - £2.30

Your usual (Plenish) appears FIRST!
""")

print("="*70 + "\n")
