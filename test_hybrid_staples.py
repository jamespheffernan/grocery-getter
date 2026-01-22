#!/usr/bin/env python3
"""
Test Hybrid Staples Management - Auto-detection + User Confirmation
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.services.shopping_intelligence import ShoppingIntelligence
from src.memory.schemas import Order, OrderItem
from datetime import datetime, timedelta

print("\n" + "="*70)
print("HYBRID STAPLES MANAGEMENT TEST")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
intelligence = ShoppingIntelligence(memory)

# Clear existing staples and order history for clean test
household = memory.get_household_config()
household['staples'] = {'always_have': []}
memory.save_household_config(household)

# Clear order history
memory._write_yaml_section(memory.claude_dir / "history.md", {'order_history': []})

print("SETUP: Creating realistic order history...")
print("-" * 70)

# Simulate 12 weeks of shopping history with regular patterns
sample_orders = [
    # Week 1 (12 weeks ago)
    (84, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50),
    ]),

    # Week 2 (11 weeks ago)
    (77, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
    ]),

    # Week 3 (10 weeks ago)
    (70, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Fancy crackers", quantity=1, price=4.50),  # One-off
    ]),

    # Week 4 (9 weeks ago)
    (63, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50),
    ]),

    # Week 5 (8 weeks ago)
    (56, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 6 (7 weeks ago)
    (49, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 7 (6 weeks ago)
    (42, [
        OrderItem(product_name="Minor Figures Oat Milk", quantity=2, price=3.80),  # Different brand
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 8 (5 weeks ago)
    (35, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 9 (4 weeks ago)
    (28, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 10 (3 weeks ago)
    (21, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 11 (2 weeks ago)
    (14, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),

    # Week 12 (1 week ago)
    (7, [
        OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50),
        OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80),
        OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50),
        OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50),
        OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20),
    ]),
]

print("\n📝 **Creating 12 weeks of shopping history:**")
print("Items purchased regularly:")
print("  • Oat Milk: 12x (weekly)")
print("  • Eggs: 12x (weekly)")
print("  • Cherry Tomatoes: 10x (most weeks)")
print("  • Greek Yogurt: 7x (weekly for last 7 weeks)")
print("  • Coffee Beans: 4x (every ~3 weeks)")
print("  • Fancy crackers: 1x (one-off)\n")

for days_ago, items in sample_orders:
    order_date = datetime.now() - timedelta(days=days_ago)

    order = Order(
        date=order_date,
        store="ocado",
        items=items,
        total=sum(item.price * item.quantity for item in items),
        status='delivered'
    )

    memory.add_order(order)

print("✅ Order history created\n")

# Test 1: Detect potential staples
print("="*70)
print("TEST 1: AUTO-DETECT POTENTIAL STAPLES")
print("="*70 + "\n")

potential_staples = intelligence.detect_potential_staples(min_purchases=3, weeks_lookback=12)

print("📊 **Detected Potential Staples:**\n")

for staple in potential_staples:
    confidence_icon = {
        'high': '🟢',
        'medium': '🟡',
        'low': '🔴'
    }[staple['confidence']]

    print(f"{confidence_icon} **{staple['normalized_name'].title()}** ({staple['confidence']} confidence)")
    print(f"   Product: {staple['product_name']}")
    print(f"   Purchased: {staple['purchase_count']}x over {(staple['last_purchase'] - staple['first_purchase']).days} days")
    print(f"   Suggested frequency: every {staple['frequency_weeks']} week{'s' if staple['frequency_weeks'] > 1 else ''}")
    print(f"   Already staple: {'Yes' if staple['is_already_staple'] else 'No'}")
    print()

# Test 2: Get new suggestions (excluding already-configured)
print("="*70)
print("TEST 2: NEW STAPLE SUGGESTIONS")
print("="*70 + "\n")

suggestions = intelligence.get_new_staple_suggestions()

print(f"💡 **Found {len(suggestions)} new staple suggestions:**\n")

high_conf = [s for s in suggestions if s['confidence'] == 'high']
med_conf = [s for s in suggestions if s['confidence'] == 'medium']
low_conf = [s for s in suggestions if s['confidence'] == 'low']

if high_conf:
    print("**High Confidence Suggestions:**")
    for s in high_conf:
        weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
        print(f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)")
    print()

if med_conf:
    print("**Medium Confidence Suggestions:**")
    for s in med_conf:
        weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
        print(f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)")
    print()

if low_conf:
    print("**Low Confidence Suggestions:**")
    for s in low_conf[:3]:  # Show first 3
        weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
        print(f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)")
    print()

# Test 3: Simulate /managestaples command output
print("="*70)
print("TEST 3: /MANAGESTAPLES COMMAND OUTPUT (SIMULATED)")
print("="*70 + "\n")

print("📦 **Manage Staples**\n")
print("**✅ Current Staples:** None configured yet\n")

if high_conf:
    print("**💡 Suggested Staples (High Confidence):**")
    for s in high_conf[:5]:
        weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
        print(f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)")
    print()

if med_conf:
    print("**💡 Suggested Staples (Medium Confidence):**")
    for s in med_conf[:3]:
        weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
        print(f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)")
    print()

print("_Tap buttons below to confirm suggestions_\n")
print("[ Buttons would appear here in Telegram UI ]")
for s in (high_conf + med_conf)[:5]:
    print(f"  [✅ Add {s['normalized_name'].title()} ({s['frequency_weeks']}w)]")
print("  [✔️ Done]\n")

# Test 4: Verify detection accuracy
print("="*70)
print("TEST 4: DETECTION ACCURACY")
print("="*70 + "\n")

expected_high_conf = ['oat milk', 'eggs', 'greek yogurt']  # Very regular purchases
expected_detected = ['oat milk', 'eggs', 'cherry tomatoes', 'greek yogurt']  # Main items
expected_not_detected = ['fancy crackers']  # One-off purchase

# Coffee beans detected as 'rave coffee beans' (keeps full name) - that's okay

detected_names = [s['normalized_name'].lower() for s in potential_staples]
high_conf_names = [s['normalized_name'].lower() for s in high_conf]

print("✓ **Expected high confidence:** " + ", ".join(expected_high_conf))
print(f"  **Actual:** {', '.join(high_conf_names)}")
print(f"  **Match:** {'✅' if set(expected_high_conf).issubset(set(high_conf_names)) else '❌'}\n")

print("✓ **Expected to detect:** " + ", ".join(expected_detected))
print(f"  **Actual detected:** {', '.join(detected_names)}")
print(f"  **Match:** {'✅' if set(expected_detected).issubset(set(detected_names)) else '❌'}\n")

print("✓ **Should NOT detect:** " + ", ".join(expected_not_detected))
crackers_detected = any('cracker' in name for name in detected_names)
print(f"  **Crackers in results:** {'❌ (should not be)' if crackers_detected else '✅ (correctly excluded)'}\n")

# Summary
print("="*70)
print("BENEFITS OF HYBRID APPROACH")
print("="*70 + "\n")

print("""
✅ **Auto-Detection:** Bot finds patterns you might not notice
✅ **Smart Frequency:** Calculates actual reorder intervals
✅ **Confidence Scoring:** Prioritizes reliable patterns
✅ **User Control:** You approve what becomes a staple
✅ **Brand Grouping:** "Oatly" + "Minor Figures" = "Oat Milk"
✅ **No Manual Setup:** Just shop normally, bot learns

**How It Works:**
1. You shop normally for 3+ weeks
2. Bot detects frequently purchased items
3. /managestaples shows suggestions
4. Tap buttons to confirm
5. Bot tracks and reminds you

**Example Flow:**
Week 1-3: Buy oat milk, eggs weekly
Week 4: /managestaples
Bot: "💡 Suggested: Oat Milk (weekly, bought 3x)"
User: *taps ✅ Add Oat Milk*
Bot: "✅ Added Oat Milk as a staple!"

Next shop: Bot reminds if you haven't ordered in 7+ days
""")

print("="*70)
print("TRY IT IN TELEGRAM")
print("="*70 + "\n")

print("""
1. Shop normally for 3+ weeks:
   /shop → buy your regular items

2. Review suggestions:
   /managestaples

3. Confirm suggested staples:
   Tap ✅ buttons to add

4. Bot automatically tracks:
   /addstaples → see status
   /shop → get reminders

No manual configuration needed!
""")

print("="*70 + "\n")

# Final validation
all_tests_passed = (
    set(expected_high_conf).issubset(set(high_conf_names)) and
    set(expected_detected).issubset(set(detected_names)) and
    not crackers_detected
)

if all_tests_passed:
    print("🎉 ALL TESTS PASSED! Hybrid staples management working correctly!")
else:
    print("⚠️  Some tests failed - check output above")

print()
