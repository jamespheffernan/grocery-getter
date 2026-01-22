#!/usr/bin/env python3
"""
Test fuzzy product matching for smart ranking.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.bot.shopping_handler import ShoppingHandler

print("\n" + "="*70)
print("FUZZY MATCHING TEST")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
handler = ShoppingHandler()

# Test scenarios: Ocado search results vs. memory
test_cases = [
    {
        "search_result": "Finnebrogue Naked Ham 5 Slices",
        "expected_memory": "Finnebrogue Better Naked 5 Slices Deli Ham",
        "expected_status": "staple"
    },
    {
        "search_result": "Yeo Valley Greek Yogurt",
        "expected_memory": "Yeo Valley Organic Greek Recipe 5% Strained Natural Yogurt",
        "expected_status": "staple"
    },
    {
        "search_result": "M&S Bananas",
        "expected_memory": "M&S Organic Fairtrade Bananas",
        "expected_status": "staple"
    },
    {
        "search_result": "Ocado Apples",
        "expected_memory": "Ocado Organic Royal Gala Apples",
        "expected_status": "staple"
    },
    {
        "search_result": "GAIL's Sourdough",
        "expected_memory": "GAIL's San Francisco Style Sourdough",
        "expected_status": "approved"
    },
    {
        "search_result": "Meridian Almond Butter",
        "expected_memory": "Meridian Smooth Almond Butter 100%",
        "expected_status": "approved"
    },
    {
        "search_result": "Boursin Garlic Cheese",
        "expected_memory": "Boursin Garlic & Herbs Soft French Cheese",
        "expected_status": "approved"
    },
    {
        "search_result": "M&S Honey Roast Ham",
        "expected_memory": "M&S British Sliced Honey Roast Ham",
        "expected_status": "trial"
    },
]

print("Testing fuzzy product matching...\n")

passed = 0
failed = 0

for i, test in enumerate(test_cases, 1):
    search_result = test["search_result"]
    expected_status = test["expected_status"]

    print(f"Test {i}: {search_result}")
    print(f"  Looking for: {test['expected_memory']}")

    # Try to find match
    matched = handler._find_matching_product(search_result)

    if matched:
        print(f"  ✓ Found: {matched.name}")
        print(f"    Status: {matched.status}")

        if matched.status == expected_status:
            print(f"  ✅ PASS - Correct status!")
            passed += 1
        else:
            print(f"  ❌ FAIL - Expected {expected_status}, got {matched.status}")
            failed += 1
    else:
        print(f"  ❌ FAIL - No match found")
        failed += 1

    print()

print("="*70)
print(f"RESULTS: {passed} passed, {failed} failed")
print("="*70)

if failed == 0:
    print("\n✅ All tests passed! Fuzzy matching is working correctly.")
    print("\nThis means:")
    print("  • Staples will rank first even if search names differ slightly")
    print("  • Approved items will rank above unknown products")
    print("  • Trial items will rank above completely unknown items")
else:
    print(f"\n⚠️  {failed} tests failed. Fuzzy matching needs improvement.")

print("\n" + "="*70)
print("RANKING SIMULATION")
print("="*70 + "\n")

# Simulate ranking mixed search results
simulated_results = [
    {"name": "Tesco Value Ham", "price": "1.50"},
    {"name": "Finnebrogue Naked Ham 5 Slices", "price": "2.80"},
    {"name": "Waitrose Essential Ham", "price": "2.20"},
    {"name": "M&S Premium Ham", "price": "3.50"},
]

print("Simulated search results for 'ham' (in store order):")
for i, p in enumerate(simulated_results, 1):
    print(f"  {i}. {p['name']} - £{p['price']}")

print("\nAfter smart ranking:")
ranked = handler._rank_products_by_preference(simulated_results)

for i, p in enumerate(ranked, 1):
    matched = handler._find_matching_product(p['name'])
    if matched:
        status_emoji = {"staple": "⭐", "approved": "✅", "trial": "🔄"}.get(matched.status, "")
        print(f"  {i}. {status_emoji} {p['name']} - £{p['price']} ({matched.status})")
    else:
        print(f"  {i}. 🆕 {p['name']} - £{p['price']} (unknown)")

print("\n✨ Your usual (Finnebrogue) should be ranked #1!")
print()
