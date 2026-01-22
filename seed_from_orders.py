#!/usr/bin/env python3
"""
Interactive script to seed memory from order history.
Mines preferences and asks for approval before writing.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.memory.schemas import Product, ProductPreference
from datetime import datetime
from collections import Counter
import re

# Order history data
ORDER_DATA = [
    ("Ocado Organic Royal Gala Apples", 4, 3.50),
    ("M&S Organic Fairtrade Bananas", 4, 1.25),
    ("Finnebrogue Better Naked 5 Slices Deli Ham", 4, 2.80),
    ("Yeo Valley Organic Greek Recipe 5% Strained Natural Yogurt", 4, 2.50),
    ("Plenish Organic Almond Unsweetened Drink Long Life", 4, 2.80),
    ("Old Mout Cider Kiwi & Lime", 3, 6.00),
    ("Pip & Nut Peanut Butter Stuffed Oat Bar Chocolate", 3, 3.50),
    ("M&S Oakham Gold Chicken Breast Fillets", 3, 7.00),
    ("Finnebrogue Naked 6 Unsmoked Back Bacon Rashers", 3, 3.50),
    ("Yeo Valley Organic Fresh Semi Skimmed Milk", 3, 1.80),
    ("Picard Shortcrust Pastry Sheets", 2, 3.20),
    ("Picard Goat's Cheese Honey & Walnut Pizza", 2, 4.50),
    ("The Tofoo Co Naked Organic Extra Firm Tofu", 2, 2.20),
    ("President Grated Emmental Cheese", 2, 2.80),
    ("Picard Organic Green Beans", 2, 2.50),
    ("Pip & Nut Smooth Almond Butter", 2, 4.50),
    ("Menier Dark Chocolate", 2, 2.20),
    ("Picard Pain Au Chocolat", 2, 3.50),
    ("Charlie Bigham's Lasagne for 2", 2, 7.00),
    ("Ocado Brown Onions", 2, 0.80),
    ("Encore Dog Tin with Chicken Fillet", 2, 1.20),
    # Additional approved products (2 purchases)
    ("GAIL's San Francisco Style Sourdough", 2, 3.80),
    ("M&S British Daffodils", 2, 5.00),
    ("Ocado Extra Large Ripe & Ready Hass Avocados", 2, 2.50),
    ("Cook With M&S Large Mint", 2, 1.00),
    ("Natoora British Roasting Potatoes", 2, 2.80),
    ("Hughes Portabellini Mushrooms", 2, 2.20),
    ("M&S Kale", 2, 1.80),
    ("Ocado British Single Cream", 2, 1.50),
    ("M&S Sweet Potato Jackets", 2, 2.50),
    ("Ocado Red Onions", 2, 0.80),
    ("Ocado Large Free Range Eggs", 2, 3.20),
    ("Ocado British Unsalted Butter", 2, 2.80),
    ("Yeo Valley Organic Spreadable Blend of Butter and Rapeseed Oil", 2, 2.50),
    ("Picard Puff Pastry", 2, 3.00),
    ("Meridian Smooth Almond Butter 100%", 2, 5.50),
    ("Meridian Smooth Peanut Butter 100%", 2, 4.50),
    ("Lindt Excellence 70% Cocoa Dark Chocolate Bar", 2, 2.50),
    ("Thai Taste Fish Sauce", 2, 2.80),
    ("Garofalo Spaghetti", 2, 2.20),
    ("Tate & Lyle Fairtrade Demerara Sugar", 2, 1.80),
    ("Ocado Luxury Quilted Toilet Tissue", 2, 8.00),
    ("M&S Red Peppers", 2, 2.00),
    ("M&S British Roast Chicken Slices", 2, 3.50),
    ("Ocado Shallots", 2, 1.50),
    ("Ocado Courgettes", 2, 1.80),
    ("Ocado Lemons Twin Pack", 2, 1.20),
    ("M&S Family Crunchy Veg Medley", 2, 2.50),
    ("Unbeleafable Rocket & Babyleaf Salad", 2, 2.00),
    ("Krakus Podwawelska Smoked Sausages", 2, 3.50),
    ("M&S British Single Cream", 2, 1.50),
    ("Boursin Garlic & Herbs Soft French Cheese", 2, 2.80),
    ("M&S Comte Cheese", 2, 4.50),
    ("Propercorn Lightly Sea Salted Multipack", 2, 3.50),
    ("Pip & Nut Peanut Butter Stuffed Oat Bar Apple and Cinnamon", 2, 3.50),
    ("Crazy Jack Organic Desiccated Coconut", 2, 2.50),
    ("Ecover Camomile & Clementine Washing Up Liquid", 2, 3.00),
    ("Dr. Oetker Bicarbonate of Soda", 2, 1.20),
    ("Merchant Gourmet Chestnut Puree", 2, 2.80),
    ("Blue Dragon Medium Egg Noodles", 2, 2.00),
    ("Biona Organic Mixed Nut Butter", 2, 5.50),
    ("Bonne Maman Strawberry Conserve", 2, 2.80),
    ("Bonne Maman Raspberry Conserve", 2, 2.80),
    ("New York Bakery Co. Plain Bagels", 2, 2.50),
    ("M&S Italian Burrata", 2, 3.50),
    ("M&S Collection Scottish Mild & Delicate Smoked Salmon", 2, 5.00),
    ("Natoora Root Ginger", 2, 1.50),
    ("Boursin Velvety Garlic & Herb Cheese Dip", 2, 2.80),
    ("Ocado Walnut Halves", 2, 3.50),
    ("Kewpie Mayonnaise", 2, 4.50),
    ("Diet Coke", 2, 7.00),
    ("Kinder Bueno Milk Chocolate & Hazelnut Bars Multipack", 2, 4.50),
    ("Daylesford Organic Brazil Nuts", 2, 4.00),
    ("Violife Epic Cheddar Flavoured Block", 2, 3.50),
    ("Il Casolare Unfiltered Extra Virgin Olive Oil", 2, 8.00),
    ("Meridian Smooth Almond Butter 100% 470g", 2, 7.50),
    ("Peppersmith Sugar Free Peppermint Dental Mints", 2, 2.50),
    ("Ocado Tea Towel", 2, 3.00),
    ("Ocado Welcome Booklet", 2, 0.00),
    ("M&S British Delbard Estivale Apples", 2, 3.00),
    ("M&S British Cox Apples", 2, 3.00),
    # Trial product (1 purchase)
    ("M&S British Sliced Honey Roast Ham", 1, 3.50),
]

def extract_brand(product_name):
    """Extract brand from product name."""
    # Common brand patterns
    brands = ["M&S", "Ocado", "Picard", "Finnebrogue", "Yeo Valley", "Plenish",
              "Old Mout", "Pip & Nut", "The Tofoo Co", "President", "Menier",
              "Charlie Bigham's", "Encore", "Bonne Maman", "Boursin", "Propercorn",
              "GAIL's", "Natoora", "Hughes", "Cook With M&S", "Thai Taste",
              "Garofalo", "Tate & Lyle", "Unbeleafable", "Krakus", "Crazy Jack",
              "Ecover", "Dr. Oetker", "Merchant Gourmet", "Blue Dragon", "Biona",
              "New York Bakery Co.", "Kewpie", "Kinder Bueno", "Daylesford",
              "Violife", "Il Casolare", "Peppersmith", "Lindt", "Meridian"]

    for brand in brands:
        if brand.lower() in product_name.lower():
            return brand
    return None

def mine_preferences(order_data):
    """Mine preferences from order history."""
    preferences = {
        'organic_count': 0,
        'total_items': len(order_data),
        'brands': Counter(),
        'categories': {
            'dairy': [],
            'meat': [],
            'produce': [],
            'frozen': [],
            'pantry': [],
            'snacks': []
        },
        'must_avoid_patterns': []
    }

    for name, count, price in order_data:
        # Count organic preference
        if 'organic' in name.lower():
            preferences['organic_count'] += count

        # Track brands
        brand = extract_brand(name)
        if brand:
            preferences['brands'][brand] += count

        # Categorize (simple keyword matching)
        name_lower = name.lower()
        if any(word in name_lower for word in ['milk', 'yogurt', 'cheese', 'cream']):
            preferences['categories']['dairy'].append((name, count))
        elif any(word in name_lower for word in ['chicken', 'bacon', 'ham', 'sausage']):
            preferences['categories']['meat'].append((name, count))
        elif any(word in name_lower for word in ['apple', 'banana', 'lemon', 'pepper', 'onion', 'salad']):
            preferences['categories']['produce'].append((name, count))
        elif 'picard' in name_lower:
            preferences['categories']['frozen'].append((name, count))
        elif any(word in name_lower for word in ['chocolate', 'bar', 'cider', 'conserve']):
            preferences['categories']['snacks'].append((name, count))

    # Detect "Naked" / "Better Naked" pattern (no nitrates preference)
    for name, count, price in order_data:
        if 'naked' in name.lower() or 'better naked' in name.lower():
            preferences['must_avoid_patterns'].append('nitrates')
            break

    return preferences

def main():
    print("\n" + "="*70)
    print("SEED MEMORY FROM ORDER HISTORY")
    print("="*70 + "\n")

    print("📦 Analyzing your order history...")
    print(f"   Found {len(ORDER_DATA)} products\n")

    # Separate by purchase count
    staples = [(name, count, price) for name, count, price in ORDER_DATA if count >= 3]
    approved = [(name, count, price) for name, count, price in ORDER_DATA if count == 2]
    trial = [(name, count, price) for name, count, price in ORDER_DATA if count == 1]

    print(f"⭐ Staples (3+ purchases): {len(staples)}")
    print(f"✅ Approved (2 purchases): {len(approved)}")
    print(f"🔄 Trial (1 purchase): {len(trial)}")
    print()

    # Mine preferences
    prefs = mine_preferences(ORDER_DATA)

    print("="*70)
    print("MINED PREFERENCES")
    print("="*70 + "\n")

    # Organic preference
    organic_pct = (prefs['organic_count'] / prefs['total_items']) * 100 if prefs['total_items'] > 0 else 0
    print(f"🌱 Organic Preference: {organic_pct:.0f}%")
    print(f"   ({prefs['organic_count']}/{prefs['total_items']} items are organic)")

    # Brand preferences
    print(f"\n🏷️  Top Brands:")
    for brand, count in prefs['brands'].most_common(5):
        print(f"   • {brand}: {count} items")

    # Category breakdown
    print(f"\n📊 Shopping Categories:")
    for category, items in prefs['categories'].items():
        if items:
            print(f"   • {category.title()}: {len(items)} products")

    # Must-avoid patterns
    if prefs['must_avoid_patterns']:
        print(f"\n⚠️  Detected Preferences:")
        print(f"   • Ham: 'Better Naked' / 'Naked' (suggests avoiding nitrates)")

    print("\n" + "="*70)
    print("PROPOSED STAPLES (3+ PURCHASES)")
    print("="*70 + "\n")

    for i, (name, count, price) in enumerate(staples, 1):
        brand = extract_brand(name)
        organic = "🌱" if 'organic' in name.lower() else ""
        print(f"{i}. {organic} {name}")
        print(f"   Purchased: {count} times | Avg Price: £{price:.2f} | Brand: {brand or 'Generic'}")
        print()

    print("="*70)
    print("APPROVAL")
    print("="*70 + "\n")

    response = input("📝 Import these staples to memory? [yes/no]: ").strip().lower()

    if response != 'yes':
        print("\n❌ Import cancelled. No changes made.")
        return

    print("\n✅ Importing to memory...")

    # Initialize memory
    memory = ClaudeMDManager(claude_dir=Path(".claude"))

    # Import staples
    imported_count = 0
    for name, count, price in staples:
        product = Product(
            name=name,
            status='staple',
            purchase_count=count,
            typical_price=price,
            last_purchased=datetime.now(),
            brand=extract_brand(name)
        )

        # Add detailed preferences for ham (nitrates)
        if 'ham' in name.lower() and 'naked' in name.lower():
            product.detailed_preferences = ProductPreference(
                must_avoid=["nitrates"],
                notes="Prefers 'Better Naked' or 'Naked' varieties without nitrates"
            )

        memory.save_product(product)
        imported_count += 1
        print(f"   ⭐ Saved: {name}")

    # Import approved items
    for name, count, price in approved:
        product = Product(
            name=name,
            status='approved',
            purchase_count=count,
            typical_price=price,
            last_purchased=datetime.now(),
            brand=extract_brand(name)
        )
        memory.save_product(product)
        imported_count += 1
        print(f"   ✅ Saved: {name}")

    # Import trial items
    for name, count, price in trial:
        product = Product(
            name=name,
            status='trial',
            purchase_count=count,
            typical_price=price,
            last_purchased=datetime.now(),
            brand=extract_brand(name)
        )
        memory.save_product(product)
        imported_count += 1
        print(f"   🔄 Saved: {name}")

    print(f"\n✅ Successfully imported {imported_count} products!")
    print(f"\n📁 Saved to: .claude/preferences.md")
    print(f"\nTo view:")
    print(f"  cat .claude/preferences.md")

    print("\n" + "="*70)
    print("WHAT HAPPENS NEXT")
    print("="*70)
    print("""
When you shop:
  • Staples (⭐) will auto-suggest: "Your usual: {product}"
  • Approved (✅) will appear first in search results
  • Trial (🔄) items will rank higher than unknown
  • New products will be ranked lowest

Next time you search for:
  • "apples" → Ocado Royal Gala Apples ⭐ (auto-select)
  • "ham" → Finnebrogue Better Naked ⭐ (auto-select)
  • "milk" → Yeo Valley Organic Semi Skimmed ⭐ (auto-select)

Shopping will be MUCH faster!
    """)
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
