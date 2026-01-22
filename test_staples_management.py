#!/usr/bin/env python3
"""
Test Phase 5: Staples Management - Auto-reorder and Reminders
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.services.shopping_intelligence import ShoppingIntelligence
from src.memory.schemas import Order, OrderItem, Staple
from datetime import datetime, timedelta

print("\n" + "="*70)
print("PHASE 5: STAPLES MANAGEMENT TEST")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
intelligence = ShoppingIntelligence(memory)

print("SETUP: Creating sample staples and order history...")
print("-" * 70)

# Create sample staples and save to household config
sample_staples = [
    Staple(name="Oat Milk", reorder_after_weeks=1, quantity="2 cartons"),
    Staple(name="Eggs", reorder_after_weeks=1, quantity="1 dozen"),
    Staple(name="Coffee Beans", reorder_after_weeks=3, quantity="1 bag"),
    Staple(name="Cherry Tomatoes", reorder_after_weeks=1, quantity="2 packs"),
    Staple(name="Greek Yogurt", reorder_after_weeks=1, quantity="500g"),
    Staple(name="Sourdough Bread", reorder_after_weeks=1, quantity="1 loaf"),
]

# Save staples to household config
household = memory.get_household_config()
household['staples'] = {
    'always_have': [staple.model_dump() for staple in sample_staples]
}
memory.save_household_config(household)

print("\n📦 **Configured Staples:**")
for staple in sample_staples:
    print(f"  • {staple.name} (reorder every {staple.reorder_after_weeks} week{'s' if staple.reorder_after_weeks > 1 else ''})")

# Create sample orders with varying dates
sample_orders = [
    # Oat Milk: ordered 2 weeks ago (DUE - should be ordered weekly)
    (14, [OrderItem(product_name="Oatly Barista Oat Milk", quantity=2, price=3.50)]),

    # Eggs: ordered 5 days ago (OK - within 1 week)
    (5, [OrderItem(product_name="Free Range Eggs", quantity=1, price=2.80)]),

    # Coffee Beans: ordered 4 weeks ago (DUE - reorder every 3 weeks)
    (28, [OrderItem(product_name="Rave Coffee Beans", quantity=1, price=8.50)]),

    # Cherry Tomatoes: ordered 11 days ago (SOON - almost due)
    (11, [OrderItem(product_name="Cherry Tomatoes", quantity=2, price=2.50)]),

    # Greek Yogurt: ordered 3 days ago (OK)
    (3, [OrderItem(product_name="Fage Greek Yogurt", quantity=1, price=3.20)]),

    # Sourdough: never ordered (NEW)
]

print("\n📝 **Creating order history:**")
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
    item_names = ", ".join([item.product_name for item in items])
    print(f"  {days_ago} days ago: {item_names}")

print()

# Test 1: Check staples due for reorder
print("="*70)
print("TEST 1: CHECK STAPLES DUE FOR REORDER")
print("="*70 + "\n")

staples_status = intelligence.check_staples_due_for_reorder(buffer_days=3)

print("📊 **Staples Status:**\n")

# Group by status
due_items = [s for s in staples_status if s['status'] == 'due']
soon_items = [s for s in staples_status if s['status'] == 'soon']
ok_items = [s for s in staples_status if s['status'] == 'ok']
new_items = [s for s in staples_status if s['status'] == 'new']

if due_items:
    print("**🔴 DUE FOR REORDER:**")
    for item in due_items:
        print(f"  • {item['name']}")
        print(f"    Last ordered: {item['last_ordered_days']} days ago")
        print(f"    Expected frequency: every {item['reorder_after_weeks']} week(s)")
        print(f"    Message: {item['message']}")
        print()

if soon_items:
    print("**🟡 REORDER SOON:**")
    for item in soon_items:
        print(f"  • {item['name']}")
        print(f"    Last ordered: {item['last_ordered_days']} days ago")
        print(f"    Message: {item['message']}")
        print()

if new_items:
    print("**🆕 NEVER ORDERED:**")
    for item in new_items:
        print(f"  • {item['name']}")
        print(f"    Message: {item['message']}")
        print()

if ok_items:
    print("**✅ WELL STOCKED:**")
    for item in ok_items:
        print(f"  • {item['name']}")
        print(f"    Last ordered: {item['last_ordered_days']} days ago")
        print(f"    Message: {item['message']}")
        print()

# Test 2: Get staples suggestions
print("="*70)
print("TEST 2: STAPLES SUGGESTIONS FOR SHOPPING")
print("="*70 + "\n")

suggestions = intelligence.suggest_staples_to_add()

print("💡 **Suggested items to add to your shop:**\n")
if suggestions:
    for item in suggestions:
        print(f"  • {item}")
    print(f"\n_Total: {len(suggestions)} item{'s' if len(suggestions) > 1 else ''} suggested_")
else:
    print("  ✅ All staples are well stocked!")

print()

# Test 3: Simulate /addstaples command output
print("="*70)
print("TEST 3: /ADDSTAPLES COMMAND OUTPUT (SIMULATED)")
print("="*70 + "\n")

print("📦 **Staples Reorder Status**\n")

if due_items:
    print("**🔴 Due for Reorder:**")
    for item in due_items:
        weeks = item['last_ordered_days'] // 7 if item['last_ordered_days'] else 0
        print(f"  • {item['name']} ({weeks} weeks ago)")
    print()

if soon_items:
    print("**🟡 Reorder Soon:**")
    for item in soon_items:
        days = item['last_ordered_days']
        print(f"  • {item['name']} ({days} days ago)")
    print()

if new_items:
    print("**🆕 Never Ordered:**")
    for item in new_items:
        print(f"  • {item['name']}")
    print()

if ok_items:
    print("**✅ Well Stocked:**")
    for item in ok_items[:5]:  # Show first 5
        days = item['last_ordered_days']
        print(f"  • {item['name']} ({days} days ago)")
    if len(ok_items) > 5:
        print(f"  _...and {len(ok_items) - 5} more_")
    print()

# Show suggestions
if suggestions:
    print(f"**💡 Suggested items to add:** {len(suggestions)}")
    print("_Use /shop and add these items to your list_\n")
    print("Suggested: " + ", ".join(suggestions[:5]))
    if len(suggestions) > 5:
        print(f", +{len(suggestions) - 5} more")
else:
    print("✅ All staples are well stocked!")

print()

# Test 4: Proactive reminder simulation
print("="*70)
print("TEST 4: PROACTIVE REMINDER (WHEN STARTING /SHOP)")
print("="*70 + "\n")

print("🛒 **Let's go shopping on Ocado!**\n")
print("Send me the items you want to buy.")
print("You can send one item per message, or multiple items separated by commas.\n")
print("Examples:")
print("• oat milk")
print("• eggs, sourdough bread, cherry tomatoes")
print("• semi-skimmed milk\n")
print("When you're done, send /done to review and add to cart.")
print("Send /cancel to stop shopping.\n")

if due_items or soon_items:
    print("💡 **Reminder:** These staples are due for reorder:")
    for staple in (due_items + soon_items)[:5]:
        if staple['status'] == 'due':
            icon = "🔴"
        else:
            icon = "🟡"

        if staple['last_ordered_days']:
            weeks = staple['last_ordered_days'] // 7
            print(f"  {icon} {staple['name']} ({weeks}w ago)")
        else:
            print(f"  {icon} {staple['name']} (never ordered)")

    if len(due_items) + len(soon_items) > 5:
        print(f"  _...and {len(due_items) + len(soon_items) - 5} more_")

    print("\n_You can use /addstaples to see all staples_")

print()

# Summary
print("="*70)
print("BENEFITS")
print("="*70 + "\n")

print("""
✅ **Auto-Tracking:** System remembers when you last ordered each staple
✅ **Proactive Reminders:** Alerts you when staples are due for reorder
✅ **Visual Status:** Color-coded indicators (🔴 due, 🟡 soon, ✅ ok)
✅ **Smart Suggestions:** Prioritizes most urgent staples first
✅ **Seamless Integration:** Reminders appear when you start shopping

**Status Levels:**
• 🔴 Due: Past the expected reorder timeframe
• 🟡 Soon: Within 3 days of reorder timeframe
• 🆕 New: Never ordered but configured as staple
• ✅ OK: Recently ordered, still in stock

**Real-World Example:**
User starts shopping with /shop

Bot reminds:
"💡 Reminder: These staples are due for reorder:
  🔴 Oat Milk (2w ago)
  🔴 Coffee Beans (4w ago)
  🟡 Cherry Tomatoes (11d ago)"

Result: User never forgets essential staples!
""")

print("="*70)
print("TRY IT IN TELEGRAM")
print("="*70 + "\n")

print("""
1. View all staples status:
   /addstaples

2. Start shopping (with automatic reminders):
   /shop

3. Check specific staple status:
   /status

Bot will proactively remind you of due staples when you shop!
""")

print("="*70 + "\n")

# Verify test results
print("TEST VERIFICATION:")
print("-" * 70)

# Expected results based on reorder logic:
# - Oat Milk: 14 days ago, reorder every 7 days => DUE
# - Coffee Beans: 28 days ago, reorder every 21 days => DUE
# - Cherry Tomatoes: 11 days ago, reorder every 7 days => DUE
# - Eggs: 5 days ago, reorder every 7 days, buffer 3 days => SOON (within 4-7 days)
# - Greek Yogurt: 3 days ago, reorder every 7 days => OK
# - Sourdough Bread: never ordered => NEW
expected_due = ['Oat Milk', 'Coffee Beans', 'Cherry Tomatoes']
expected_soon = ['Eggs']
expected_ok = ['Greek Yogurt']
expected_new = ['Sourdough Bread']

actual_due = [s['name'] for s in due_items]
actual_soon = [s['name'] for s in soon_items]
actual_ok = [s['name'] for s in ok_items]
actual_new = [s['name'] for s in new_items]

print(f"✓ Expected DUE: {expected_due}")
print(f"  Actual DUE: {actual_due}")
print(f"  Match: {'✅' if set(expected_due) == set(actual_due) else '❌'}\n")

print(f"✓ Expected SOON: {expected_soon}")
print(f"  Actual SOON: {actual_soon}")
print(f"  Match: {'✅' if set(expected_soon) == set(actual_soon) else '❌'}\n")

print(f"✓ Expected OK: {expected_ok}")
print(f"  Actual OK: {actual_ok}")
print(f"  Match: {'✅' if set(expected_ok) == set(actual_ok) else '❌'}\n")

print(f"✓ Expected NEW: {expected_new}")
print(f"  Actual NEW: {actual_new}")
print(f"  Match: {'✅' if set(expected_new) == set(actual_new) else '❌'}\n")

if (set(expected_due) == set(actual_due) and
    set(expected_soon) == set(actual_soon) and
    set(expected_ok) == set(actual_ok) and
    set(expected_new) == set(actual_new)):
    print("🎉 ALL TESTS PASSED! Phase 5 working correctly!")
else:
    print("⚠️  Some tests failed - check output above")

print()
