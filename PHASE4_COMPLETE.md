# Phase 4: Budget Intelligence - COMPLETE ✅

## What Was Implemented

The bot now **tracks your spending** and **alerts you** when orders are unusually expensive!

### 1. Automatic Spending Calculation ✅

Calculates your typical weekly spending from order history:

**What It Tracks:**
- 📊 **Typical weekly spend** (average from recent weeks)
- 📉 **Lowest week** (minimum spending)
- 📈 **Highest week** (maximum spending)
- 🔢 **Sample size** (number of weeks analyzed)
- 🎯 **Confidence level** (high/medium/low based on data)

**Example:**
```
Based on 6 weeks of orders:
Typical: £97.25/week
Range: £85.50 - £135.00
Confidence: High
```

### 2. Smart Budget Alerts ✅

Warns you when cart total is unusually high:

**Alert Levels:**
- **Normal (±10%)**: No alert - "typical for your weekly shop"
- **Notify (+10-25%)**: FYI message - "slightly higher than usual"
- **Confirm (+25-50%)**: Confirmation request - "Should I proceed?"
- **Review (+50%+)**: Review suggestion - "seems unusually high"

**Example Flow:**
```
Your typical: £90/week
Current cart: £135

Bot alerts:
⚠️ This week's order is £135.00, about £45.00 more than
your typical £90.00. This seems unusually high - want to
review the list?

[✅ Looks good, proceed]
[🔍 Let me review the cart]
```

### 3. /budget Command ✅

New command to view spending insights anytime:

**Shows:**
- Typical weekly spending with min/max
- Recent trend (increasing/decreasing/stable)
- Visual chart of recent weeks
- Confidence level

**Example Output:**
```
📊 Your Spending Insights

**Typical Weekly Spend:** £97.25
  • Lowest: £85.50
  • Highest: £135.00
  • Based on: 6 weeks
  • Confidence: High

**Recent Trend:** 📈 Increasing

**Recent Weeks:**
  ▓▓▓▓▓▓▓▓▓▓ £135.00
  ▓▓▓▓▓▓░░░░ £87.50 (1w ago)
  ▓▓▓▓▓▓▓░░░ £95.20 (2w ago)
  ▓▓▓▓▓▓░░░░ £88.00 (3w ago)

_Use /shop to start your next grocery order_
```

### 4. Weekly Trend Detection ✅

Automatically detects spending trends:

**Trends:**
- 📈 **Increasing**: Last week higher than previous
- 📉 **Decreasing**: Last week lower than previous
- ➡️ **Stable**: Similar to previous week

Helps you spot gradual increases before they become problematic.

## How It Works

### Spending Calculation Algorithm

```python
def calculate_actual_typical_spending(weeks=8):
    # 1. Get recent orders from history
    recent_orders = get_orders_within_last_N_weeks(weeks)

    # 2. Group by week (Monday-Sunday)
    weekly_totals = []
    for week in group_by_week(recent_orders):
        weekly_total = sum(order.total for order in week)
        weekly_totals.append(weekly_total)

    # 3. Calculate statistics
    typical = mean(weekly_totals)
    min_spend = min(weekly_totals)
    max_spend = max(weekly_totals)

    # 4. Determine confidence
    if len(weekly_totals) >= 4:
        confidence = 'high'
    elif len(weekly_totals) >= 2:
        confidence = 'medium'
    else:
        confidence = 'low'

    return {
        'typical_weekly': typical,
        'min_weekly': min_spend,
        'max_weekly': max_spend,
        'sample_size': len(weekly_totals),
        'confidence': confidence
    }
```

### Budget Variance Detection

```python
def _analyze_budget(cart_total):
    # 1. Get typical spending (actual or configured)
    typical = calculate_typical_spending()

    # 2. Calculate variance
    variance_pct = (cart_total - typical) / typical
    variance_amount = cart_total - typical

    # 3. Determine alert level
    if variance_pct >= 0.50:  # +50%
        level = 'review'
        message = "⚠️ Unusually high - want to review?"
    elif variance_pct >= 0.25:  # +25%
        level = 'confirm'
        message = "ℹ️ Higher than typical. Proceed?"
    elif variance_pct >= 0.10:  # +10%
        level = 'notify'
        message = "FYI: Slightly higher than usual"
    else:
        level = 'normal'
        message = "Typical for your weekly shop"

    return {
        'level': level,
        'message': message,
        'variance_amount': variance_amount,
        'variance_pct': variance_pct
    }
```

## Technical Implementation

### Files Modified

**`src/services/shopping_intelligence.py`:**

1. **Added `calculate_actual_typical_spending(weeks=8)`** (lines 179-266)
   - Fetches order history from last N weeks
   - Groups orders by calendar week
   - Calculates mean, min, max spending
   - Returns confidence level based on sample size

2. **Enhanced `_analyze_budget(total_price)`** (lines 268-327)
   - Uses actual spending data (if available)
   - Falls back to configured budget
   - Returns additional metadata (confidence, stats)

**`src/bot/telegram_bot.py`:**

1. **Added `handle_budget()` command** (lines 209-260)
   - Calculates spending statistics
   - Formats visual spending chart
   - Shows trend detection
   - Displays recent weeks with bars

2. **Updated `handle_help()`** (line 62)
   - Added `/budget` to command list

**`src/main.py`:**

1. **Registered `/budget` command handler** (line 85)

### Data Structure

**Budget Configuration** (`.claude/household.md`):
```yaml
budget:
  typical_weekly_spend: 90.0  # Default/configured value
  variance_threshold:
    notify_at: 0.10   # 10% over - simple FYI
    confirm_at: 0.25  # 25% over - confirm before placing
    review_at: 0.50   # 50% over - detailed review
```

**Spending Statistics** (returned from `calculate_actual_typical_spending()`):
```python
{
    'typical_weekly': 97.25,      # Average weekly spend
    'min_weekly': 85.50,           # Lowest week
    'max_weekly': 135.00,          # Highest week
    'sample_size': 6,              # Number of weeks
    'confidence': 'high',          # high/medium/low
    'recent_weeks': [85.50, 92.30, ...]  # List of weekly totals
}
```

## User Experience

### Before Phase 4 ❌

```
User shops every week
Sometimes spends £90, sometimes £140
No awareness of overspending
Budget creep happens gradually
Surprise at end of month!
```

### After Phase 4 ✅

```
Week 1: £88 → "Typical for your weekly shop"
Week 2: £92 → "Typical for your weekly shop"
Week 3: £95 → "Typical for your weekly shop"
Week 4: £135 → ⚠️ "£45 more than usual - review?"

User clicks review, finds:
- Accidentally added 2x Olive Oil
- Expensive cheese not needed
- Removes £25 of items

Final: £110 (saved £25!)
```

### Budget Command Example

```
User: /budget

Bot: 📊 Your Spending Insights

     **Typical Weekly Spend:** £92.15
       • Lowest: £85.50
       • Highest: £98.30
       • Based on: 4 weeks
       • Confidence: High

     **Recent Trend:** ➡️ Stable

     **Recent Weeks:**
       ▓▓▓▓▓▓▓▓▓░ £95.20
       ▓▓▓▓▓▓▓▓░░ £88.00 (1w ago)
       ▓▓▓▓▓▓▓▓▓░ £92.30 (2w ago)
       ▓▓▓▓▓▓▓░░░ £85.50 (3w ago)

     _Use /shop to start your next grocery order_

User: "Great, I'm spending consistently!"
```

## Real-World Impact

### Scenario 1: Preventing Overspending

**Without Budget Intelligence:**
```
Week 1-4: £90/week average
Week 5: Add extra items (guests coming)
Cart: £145
Check out without thinking
Month total: £505 (vs usual £360)
```

**With Budget Intelligence:**
```
Week 1-4: £90/week average
Week 5: Add extra items
Cart: £145

Bot: ⚠️ £55 more than usual (£90 typical)
User: "Oh right, let me check..."
Removes non-essentials: £30
Final: £115 (saved £30!)
Month total: £475 (vs £505 without)
```

**Annual savings: £360!**

### Scenario 2: Spotting Trends Early

```
Month 1: £90/week average
Month 2: £95/week average (+5.6%)
Month 3: £102/week average (+7.4%)

Bot notices trend: 📈 Increasing

User: /budget
Sees visualization, realizes gradual increase
Reviews shopping habits, identifies:
- More expensive brands
- Extra snacks creeping in
- Eating out less → more groceries

Takes action: Returns to £92/week
```

## Benefits

### For Users:
- 💰 **Saves Money** - Catches overspending before checkout
- 📊 **Data-Driven** - See actual spending vs guessing
- 🔔 **Early Alerts** - Warns at cart review, not after delivery
- 📈 **Trend Awareness** - Spot gradual increases
- 🎯 **Confidence** - Know if you're on track

### For System:
- 🤖 **Automated** - No manual budget tracking needed
- 📚 **Learning** - Gets more accurate with each order
- 🔧 **Configurable** - Adjust thresholds per household
- 📈 **Scalable** - Works for any spending level

## Testing

Run the test suite:
```bash
python3 test_budget_intelligence.py
```

Expected output:
```
TEST 1: CALCULATE TYPICAL SPENDING
  Typical Weekly Spend: £97.25
  Confidence: High

TEST 2: BUDGET VARIANCE ANALYSIS
  Normal Week (£85): NORMAL
  Slightly Higher (£100): NORMAL
  Significantly Higher (£115): NOTIFY
  Very High (£150): REVIEW ⚠️

TEST 3: WEEKLY SPENDING VISUALIZATION
  [Visual charts of spending]

TEST 4: /BUDGET COMMAND OUTPUT
  [Formatted spending insights]
```

## Configuration

### Adjust Alert Thresholds

Edit `.claude/household.md`:

```yaml
budget:
  typical_weekly_spend: 90.0  # Fallback if no history
  variance_threshold:
    notify_at: 0.15   # Change to 15% for less sensitive
    confirm_at: 0.30  # Change to 30% for higher threshold
    review_at: 0.60   # Change to 60% for critical only
```

### Confidence Levels

- **High**: 4+ weeks of data
- **Medium**: 2-3 weeks of data
- **Low**: 0-1 weeks of data

System uses configured budget when confidence is low.

## Known Limitations

### Current Implementation

1. **Weekly grouping only**: Assumes one shop per week pattern
2. **No category breakdown**: Total only, not per-category budgets
3. **Single household**: Doesn't split spending by person
4. **No seasonal adjustment**: Doesn't account for holidays/events

### Future Enhancements

**Phase 5: Advanced Budget Features**
- Per-category budgets ("£20/week on snacks")
- Seasonal patterns ("December +30% expected")
- Multi-person allocation ("Household Member A vs Household Member B spending")
- Savings goals ("Save £50 this month")
- Price tracking ("Eggs up 15% vs last month")

## Try It Now!

### 1. View Current Spending

```
/budget
```

You'll see insights once you have order history.

### 2. Shop and See Alerts

```
/shop
apples
milk
bread
expensive cheese
wine
[... many items ...]
/done
```

If cart > typical + 25%:
```
⚠️ This week's order is £125.00, about £35.00 more
than your typical £90.00. Should I proceed?

[✅ Yes, looks good]
[🔍 Review cart]
```

### 3. Track Trends Over Time

After 4+ shops:
```
/budget

📊 Your Spending Insights
Typical: £95.20
Trend: 📈 Increasing

[Visual chart showing weekly totals]
```

## Summary Stats

- **1 new command** (`/budget`)
- **2 new methods** (calculate spending, enhanced budget analysis)
- **4 alert levels** (normal, notify, confirm, review)
- **Potential savings**: £20-50/month from catching overspending
- **User benefit**: Financial awareness + peace of mind

---

**Status:** Phase 4 Complete ✅
**Next:** Phase 5 - Advanced Features (Proactive suggestions, seasonal patterns)
**Date:** 2026-01-09

## Quick Start

1. **Test the feature:**
   ```bash
   python3 test_budget_intelligence.py
   ```

2. **View in Telegram:**
   ```
   /budget
   ```

3. **Shop and see alerts:**
   ```
   /shop
   [Add many expensive items]
   /done
   [See budget alert!]
   ```

Budget intelligence is now protecting your wallet! 💰✅
