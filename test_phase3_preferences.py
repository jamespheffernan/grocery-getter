#!/usr/bin/env python3
"""
Test Phase 3: Detailed Preferences - Ingredient and Brand Checking
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.bot.shopping_handler import ShoppingHandler

print("\n" + "="*70)
print("PHASE 3: DETAILED PREFERENCES TEST")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
handler = ShoppingHandler()

# Test 1: Check if ham preference exists
print("TEST 1: Checking seeded preferences...")
print("-" * 70)

ham_products = []
all_products = memory.get_all_products()
for product in all_products.values():
    if 'ham' in product.name.lower():
        ham_products.append(product)

print(f"Found {len(ham_products)} ham product(s) in memory:\n")
for product in ham_products:
    print(f"  Name: {product.name}")
    print(f"  Status: {product.status}")
    print(f"  Brand: {product.brand}")
    print(f"  Purchase count: {product.purchase_count}")
    if product.detailed_preferences:
        prefs = product.detailed_preferences
        print(f"  Preferences:")
        if prefs.must_avoid:
            print(f"    Must avoid: {prefs.must_avoid}")
        if prefs.preferred_brand:
            print(f"    Preferred brand: {prefs.preferred_brand}")
        if prefs.notes:
            print(f"    Notes: {prefs.notes}")
    print()

# Test 2: Check preference violations
print("\n" + "="*70)
print("TEST 2: Preference Violation Detection")
print("="*70 + "\n")

# Simulate user searching for "ham" and selecting different products
test_scenarios = [
    {
        "name": "✅ GOOD: User selects their usual (Finnebrogue)",
        "item_name": "ham",
        "selected_product": {
            "name": "Finnebrogue Better Naked 5 Slices Deli Ham",
            "price": "2.80"
        }
    },
    {
        "name": "⚠️  WARNING: User selects different brand (may have nitrates)",
        "item_name": "ham",
        "selected_product": {
            "name": "Tesco Finest Honey Roast Ham",
            "price": "2.50"
        }
    },
    {
        "name": "🚫 VIOLATION: Product explicitly contains nitrates",
        "item_name": "ham",
        "selected_product": {
            "name": "M&S Premium Ham with Nitrates",
            "price": "3.00"
        }
    }
]

for scenario in test_scenarios:
    print(f"**{scenario['name']}**\n")
    print(f"Searching for: '{scenario['item_name']}'")
    print(f"Selected: {scenario['selected_product']['name']}")
    print(f"Price: £{scenario['selected_product']['price']}\n")

    # Check for violations
    warnings = handler._check_preference_violations(
        scenario['item_name'],
        scenario['selected_product']
    )

    if warnings:
        print("Warnings detected:")
        for warning in warnings:
            print(f"  {warning}")
    else:
        print("✅ No warnings - product matches preferences!")

    print("\n" + "-" * 70 + "\n")

# Test 3: Expected user flow
print("="*70)
print("EXPECTED USER FLOW IN TELEGRAM BOT")
print("="*70 + "\n")

print("""
**Scenario: User searches for "ham"**

1. User types: ham
2. Bot searches Ocado, finds 4 products:
   - Finnebrogue Better Naked Ham ⭐ £2.80
   - Tesco Finest Ham £2.50
   - M&S Premium Ham £3.00
   - Waitrose Essential Ham £2.20

3. User clicks option 2: "Tesco Finest Ham"

4. Bot detects preference violation:
   ┌────────────────────────────────────────┐
   │ **Preference Check for: ham**          │
   │                                        │
   │ You selected:                          │
   │ **Tesco Finest Ham**                   │
   │ £2.50                                  │
   │                                        │
   │ **Heads up:**                          │
   │ ⚠️ Different brand than usual          │
   │    (Finnebrogue) - may not avoid      │
   │    **nitrates**                        │
   │                                        │
   │ _Your usual: Finnebrogue Better        │
   │  Naked 5 Slices Deli Ham_             │
   │                                        │
   │ **Do you want to add this anyway?**   │
   │                                        │
   │ [✅ Yes, add this]                     │
   │ [🔙 Choose different product]         │
   └────────────────────────────────────────┘

5. If user clicks "Yes, add this":
   - Product added to cart
   - Moves to next item

6. If user clicks "Choose different product":
   - Returns to product selection
   - Can pick option 1 (usual) or another

**Benefits:**
- Protects dietary preferences automatically
- Reminds user of their usual choice
- Still allows flexibility to override
- No need to manually check ingredients
""")

print("="*70)
print("HOW IT WORKS")
print("="*70 + "\n")

print("""
**Preference Checking Algorithm:**

1. When user selects a product:
   - Extract generic item name (e.g., "ham")
   - Search memory for products matching that category
   - Find products with detailed_preferences set

2. Check selected product against preferences:
   - must_avoid: Does product name contain avoided ingredients?
   - preferred_brand: Is this a different brand?
   - must_have: Missing required attributes?
   - preferred_size: Different size than usual?

3. If violations found:
   - Show warning message with specifics
   - Ask user to confirm or choose different
   - Log the decision

4. Track over time:
   - If user keeps overriding, could adjust preferences
   - If user never selects alternatives, strengthen preference
   - Build confidence in brand/ingredient patterns

**Limitations of Current Implementation:**
- Brand detection is heuristic (name matching)
- Ingredient detection relies on product name
  (ideally would parse actual ingredient lists)
- Simple pattern matching for size/requirements

**Future Enhancements:**
- API integration to get actual ingredients
- Learn from corrections (user says "no nitrates" but product has them)
- More sophisticated matching (synonyms, variants)
- Confidence scores for preferences
""")

print("="*70)
print("READY TO TEST!")
print("="*70 + "\n")

print("""
To test in the bot:

1. Start the bot:
   python3 src/main.py

2. In Telegram:
   /shop
   ham
   [Select a product that's NOT your usual]

3. You should see the preference warning!

4. Try both options:
   - "Yes, add this" → adds product, moves on
   - "Choose different product" → back to selection

5. Verify your usual ham auto-suggests first (Phase 2)

Next: Implement /setpref command to manually add preferences!
""")

print("="*70 + "\n")
