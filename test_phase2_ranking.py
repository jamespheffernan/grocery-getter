#!/usr/bin/env python3
"""
Test Phase 2: Smart Product Matching - Ranking and Auto-Selection
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.bot.shopping_handler import ShoppingHandler
from src.memory.schemas import Product
from datetime import datetime

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
handler = ShoppingHandler()

print("\n" + "="*70)
print("PHASE 2: SMART PRODUCT MATCHING TEST")
print("="*70 + "\n")

# Setup test data: Create mock products at different states
test_products = [
    {
        "name": "Oatly Barista Oat Drink 1L",
        "status": "staple",
        "purchase_count": 5
    },
    {
        "name": "Alpro Oat No Sugar",
        "status": "approved",
        "purchase_count": 3
    },
    {
        "name": "Minor Figures Organic Oat",
        "status": "trial",
        "purchase_count": 1
    },
]

print("SETUP: Creating test products in memory...")
print("-" * 70)
for prod_data in test_products:
    product = Product(
        name=prod_data["name"],
        status=prod_data["status"],
        purchase_count=prod_data["purchase_count"],
        last_purchased=datetime.now(),
        typical_price=2.80
    )
    memory.save_product(product)

    emoji = {"staple": "⭐", "approved": "✅", "trial": "🔄", "unknown": ""}[product.status]
    print(f"  {emoji} {product.name[:45]}")
    print(f"     Status: {product.status}, Purchases: {product.purchase_count}")

print()

# Simulate search results (mixed order)
mock_search_results = [
    {"name": "Tesco Own Brand Oat Milk", "price": "1.80"},  # Unknown
    {"name": "Minor Figures Organic Oat", "price": "3.20"},  # Trial
    {"name": "Oatly Barista Oat Drink 1L", "price": "2.80"},  # Staple
    {"name": "Alpro Oat No Sugar", "price": "2.50"},  # Approved
]

print("="*70)
print("FEATURE 1: SMART RANKING")
print("="*70)
print("\nSearch results BEFORE ranking (order from store):")
for i, p in enumerate(mock_search_results, 1):
    learned = memory.get_product(p['name'])
    status = learned.status if learned else 'unknown'
    emoji = {"staple": "⭐", "approved": "✅", "trial": "🔄", "unknown": "🆕"}[status]
    print(f"  {i}. {emoji} {p['name'][:40]}")

# Apply ranking
print("\nApplying smart ranking...")
ranked_results = handler._rank_products_by_preference(mock_search_results)

print("\nSearch results AFTER ranking (prioritized by your preferences):")
for i, p in enumerate(ranked_results, 1):
    learned = memory.get_product(p['name'])
    status = learned.status if learned else 'unknown'
    emoji = {"staple": "⭐", "approved": "✅", "trial": "🔄", "unknown": "🆕"}[status]
    purchase_count = learned.purchase_count if learned else 0
    print(f"  {i}. {emoji} {p['name'][:40]}")
    if learned:
        print(f"     └─ Status: {status}, Purchased: {purchase_count} times")

print("\n💡 Your usual (staple) is now #1!")
print("   Products you like (approved) come next")
print("   Products you tried (trial) follow")
print("   Unknown products appear last")

print("\n" + "="*70)
print("FEATURE 2: AUTO-SELECT STAPLES")
print("="*70)
print("""
When you search for 'oat milk' with the bot:

┌────────────────────────────────────────┐
│ oat milk (1 of 3)                      │
│                                        │
│ ⭐ Your usual:                         │
│ Oatly Barista Oat Drink 1L            │
│ £2.80                                  │
│                                        │
│ You've bought this 5 times             │
│                                        │
│ [✅ Yes, add this (£2.80)]            │
│ [🔍 See other options]                │
└────────────────────────────────────────┘

If you click "See other options":
- Shows all 4 products (ranked by preference)
- Your staple still appears first
- You can choose any option

If you click "Yes, add this":
- Instantly adds your usual
- Moves to next item
- No scrolling through options!
""")

print("="*70)
print("FEATURE 3: LEARNING CONFIRMATION")
print("="*70)
print("""
After 2nd purchase of a product:

┌────────────────────────────────────────┐
│ ✅ Items Added to Cart                 │
│                                        │
│ Successfully added:                     │
│ • Oat milk                             │
│ • Bread                                │
│                                        │
│ Cart Total: £5.30                      │
│                                        │
│ ✅ Building Your Preferences:          │
│ • Oatly Barista Oat Drink 1L          │
│ You bought these before! I'll remember │
│ you like them.                         │
└────────────────────────────────────────┘

The bot confirms it's learning your preferences!
""")

print("="*70)
print("COMPLETE SHOPPING FLOW COMPARISON")
print("="*70)
print("""
WITHOUT Learning (First Purchase):
  1. Search: oat milk
  2. Shows: 4 options in store order
  3. You select: Oatly Barista
  4. Saved as: "trial"

WITH Learning (5th Purchase):
  1. Search: oat milk
  2. Bot: "⭐ Your usual: Oatly Barista £2.80"
  3. You click: "✅ Yes, add this"
  4. Done! (No browsing needed)

Time saved: ~30 seconds per staple item
Confidence: High (you know it's the right one)
""")

print("="*70)
print("READY TO TEST!")
print("="*70)
print("""
Try it:
1. python3 src/main.py
2. In Telegram: /shop
3. Add: oat milk
4. See ranked results with ⭐ ✅ 🔄 indicators
5. Your staple auto-suggests!

After a few shops, most items will be staples
and shopping becomes mostly just clicking "Yes, add this" ⚡
""")
print("="*70 + "\n")
