#!/usr/bin/env python3
"""
Test Phase 4: Budget Intelligence - Spending Tracking and Alerts
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.memory.claude_md_manager import ClaudeMDManager
from src.services.shopping_intelligence import ShoppingIntelligence
from src.memory.schemas import Order, OrderItem
from datetime import datetime, timedelta

print("\n" + "="*70)
print("PHASE 4: BUDGET INTELLIGENCE TEST")
print("="*70 + "\n")

# Initialize
memory = ClaudeMDManager(claude_dir=Path(".claude"))
intelligence = ShoppingIntelligence(memory)

print("SETUP: Creating sample order history...")
print("-" * 70)

# Create 6 weeks of sample orders with varying totals
sample_orders = [
    (6, 85.50),   # 6 weeks ago
    (5, 92.30),   # 5 weeks ago
    (4, 88.00),   # 4 weeks ago
    (3, 95.20),   # 3 weeks ago
    (2, 87.50),   # 2 weeks ago
    (1, 135.00),  # 1 week ago - unusually high!
]

for weeks_ago, total in sample_orders:
    order_date = datetime.now() - timedelta(weeks=weeks_ago)

    # Create some dummy items
    items = [
        OrderItem(product_name="Apples", quantity=1, price=3.50),
        OrderItem(product_name="Milk", quantity=1, price=2.80),
        OrderItem(product_name="Bread", quantity=1, price=2.50),
    ]

    order = Order(
        date=order_date,
        store="ocado",
        items=items,
        total=total,
        status='delivered'
    )

    memory.add_order(order)
    print(f"  Week {weeks_ago if weeks_ago > 0 else 'current'}: £{total:.2f}")

print()

# Test 1: Calculate typical spending
print("="*70)
print("TEST 1: CALCULATE TYPICAL SPENDING")
print("="*70 + "\n")

stats = intelligence.calculate_actual_typical_spending(weeks=8)

print(f"📊 **Spending Statistics:**\n")
print(f"  Typical Weekly Spend: £{stats['typical_weekly']:.2f}")
print(f"  Lowest Week: £{stats['min_weekly']:.2f}")
print(f"  Highest Week: £{stats['max_weekly']:.2f}")
print(f"  Sample Size: {stats['sample_size']} weeks")
print(f"  Confidence: {stats['confidence'].title()}")
print()

# Show trend
if len(stats['recent_weeks']) >= 2:
    recent = stats['recent_weeks'][-2:]
    if recent[-1] > recent[-2]:
        trend = "📈 Increasing (last week higher)"
    elif recent[-1] < recent[-2]:
        trend = "📉 Decreasing (last week lower)"
    else:
        trend = "➡️ Stable"
    print(f"  Recent Trend: {trend}")
    print()

# Test 2: Budget variance analysis
print("="*70)
print("TEST 2: BUDGET VARIANCE ANALYSIS")
print("="*70 + "\n")

test_scenarios = [
    (85.00, "Normal Week"),
    (100.00, "Slightly Higher (+10%)"),
    (115.00, "Significantly Higher (+25%)"),
    (150.00, "Very High (+50%)"),
]

for cart_total, scenario_name in test_scenarios:
    print(f"**Scenario: {scenario_name}** (Cart: £{cart_total:.2f})")

    analysis = intelligence._analyze_budget(cart_total)

    print(f"  Level: {analysis['level'].upper()}")
    print(f"  Variance: £{analysis['variance_amount']:+.2f} ({analysis['variance_pct']*100:+.1f}%)")
    print(f"  Message: {analysis['message']}")
    print()

# Test 3: Visualize weekly spending
print("="*70)
print("TEST 3: WEEKLY SPENDING VISUALIZATION")
print("="*70 + "\n")

print("Recent weeks (most recent first):\n")
for i, week_total in enumerate(reversed(stats['recent_weeks']), 1):
    weeks_ago = "" if i == 1 else f" ({i-1}w ago)"
    bar_length = int((week_total / stats['max_weekly']) * 15)
    bar = "▓" * bar_length + "░" * (15 - bar_length)

    # Color code based on variance from typical
    variance = week_total - stats['typical_weekly']
    if variance > stats['typical_weekly'] * 0.25:
        marker = "⚠️ "
    elif variance > stats['typical_weekly'] * 0.10:
        marker = "ℹ️ "
    else:
        marker = "✅ "

    print(f"  {marker}{bar} £{week_total:.2f}{weeks_ago}")

print()

# Test 4: Budget command output simulation
print("="*70)
print("TEST 4: /BUDGET COMMAND OUTPUT (SIMULATED)")
print("="*70 + "\n")

print("📊 **Your Spending Insights**\n")
print(f"**Typical Weekly Spend:** £{stats['typical_weekly']:.2f}")
print(f"  • Lowest: £{stats['min_weekly']:.2f}")
print(f"  • Highest: £{stats['max_weekly']:.2f}")
print(f"  • Based on: {stats['sample_size']} weeks")
print(f"  • Confidence: {stats['confidence'].title()}\n")

if len(stats['recent_weeks']) >= 2:
    recent_trend = stats['recent_weeks'][-2:]
    if recent_trend[-1] > recent_trend[-2]:
        trend = "📈 Increasing"
    elif recent_trend[-1] < recent_trend[-2]:
        trend = "📉 Decreasing"
    else:
        trend = "➡️ Stable"
    print(f"**Recent Trend:** {trend}\n")

print("**Recent Weeks:**")
for i, week_total in enumerate(reversed(stats['recent_weeks'][:4]), 1):
    weeks_ago = "" if i == 1 else f" ({i-1}w ago)"
    bar_length = int((week_total / stats['max_weekly']) * 10)
    bar = "▓" * bar_length + "░" * (10 - bar_length)
    print(f"  {bar} £{week_total:.2f}{weeks_ago}")

print("\n_Use /shop to start your next grocery order_")

print("\n" + "="*70)
print("BENEFITS")
print("="*70 + "\n")

print("""
✅ **Automatic Tracking:** No manual entry - learns from orders
✅ **Smart Alerts:** Warns you before overspending
✅ **Trend Detection:** Spots spending increases early
✅ **Visual Insights:** Easy-to-read spending charts
✅ **Confidence Scoring:** Shows data reliability

**Alert Levels:**
• Normal (±10%): No alert
• Notify (+10-25%): FYI message
• Confirm (+25-50%): Ask before placing order
• Review (+50%+): Suggest reviewing cart

**Real-World Example:**
Week 1-5: ~£90/week
Week 6: £135 cart

Bot alerts: "⚠️ This week's order is £135.00, about £45 more
than your typical £90.00. This seems unusually high - want
to review the list?"

Result: User reviews, finds duplicate items, saves £20!
""")

print("="*70)
print("TRY IT IN TELEGRAM")
print("="*70 + "\n")

print("""
1. View spending insights:
   /budget

2. During shopping, bot automatically alerts if spending is high:
   /shop
   [Add items...]
   /done

   If total > typical + 25%:
   "⚠️ This order is £X more than usual. Want to review?"

3. Make informed decisions with real data!
""")

print("="*70 + "\n")
