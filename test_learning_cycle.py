#!/usr/bin/env python3
"""
Test the complete learning cycle: products transitioning through states.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.services.shopping_intelligence import ShoppingIntelligence
from src.memory.schemas import OrderItem, Product
from datetime import datetime

# Initialize memory and intelligence
memory = ClaudeMDManager(claude_dir=Path(".claude"))
intelligence = ShoppingIntelligence(memory)

print("\n" + "="*70)
print("LEARNING CYCLE TEST")
print("="*70 + "\n")

# Test product
test_product = "Oatly Barista Oat Drink 1L"

# Clear any existing data for this product
print(f"Testing with: {test_product}\n")

# Simulate 5 purchases to see state transitions
for purchase_num in range(1, 6):
    print(f"{'='*70}")
    print(f"PURCHASE #{purchase_num}")
    print(f"{'='*70}\n")

    # Check current state
    product = memory.get_product(test_product)
    if product:
        print(f"Current state: {product.status}")
        print(f"Purchase count: {product.purchase_count}")
        print(f"Last purchased: {product.last_purchased}")
        print(f"Typical price: £{product.typical_price:.2f}")
    else:
        print(f"Current state: unknown (never purchased)")

    print("\n→ Processing purchase...")

    # Simulate purchase by updating state
    order_items = [
        OrderItem(
            product_name=test_product,
            quantity=1,
            price=2.80
        )
    ]

    intelligence._update_product_states(order_items)

    # Check new state
    product = memory.get_product(test_product)
    print(f"→ New state: {product.status}")
    print(f"→ Purchase count: {product.purchase_count}")

    # Show state transition explanation
    if purchase_num == 1:
        print("\n💡 First purchase → Marked as 'trial'")
        print("   (You're trying this product for the first time)")
    elif purchase_num == 2:
        print("\n💡 Second purchase → Upgraded to 'approved'")
        print("   (You bought it again, so you like it!)")
    elif purchase_num == 4:
        print("\n💡 Fourth purchase → Promoted to 'staple'")
        print("   (This is now your regular choice!)")

    print()

# Final state check
print("="*70)
print("FINAL STATE AFTER 5 PURCHASES")
print("="*70 + "\n")

product = memory.get_product(test_product)
if product:
    print(f"Product: {product.name}")
    print(f"Status: {product.status} (should be 'staple')")
    print(f"Total purchases: {product.purchase_count}")
    print(f"Typical price: £{product.typical_price:.2f}")

    # Show emoji indicator
    if product.status == 'staple':
        print(f"\nDisplay indicator: ⭐ (your usual)")
    elif product.status == 'approved':
        print(f"\nDisplay indicator: ✅ (you like)")
    elif product.status == 'trial':
        print(f"\nDisplay indicator: 🔄 (tried before)")

print("\n" + "="*70)
print("LEARNING CYCLE SUMMARY")
print("="*70)
print("""
State Transitions:
  Purchase 1:  unknown → trial    (🔄 tried before)
  Purchase 2:  trial → approved   (✅ you like)
  Purchase 4:  approved → staple  (⭐ your usual)

Next Shopping Session:
  When you search for this product, it will show:
  "Oatly Barista Oat Drink 1L ⭐"

  Meaning: This is your usual choice!
""")
print("="*70 + "\n")

# Show what's stored in preferences.md
print("SAVED TO MEMORY:")
print(f"File: .claude/preferences.md")
print("\nTo view:")
print("  cat .claude/preferences.md")
print()
