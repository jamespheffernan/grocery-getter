# Personal Grocery Shopper Agent - Implementation Plan v2

## Executive Summary

This document synthesizes the product specification with current technical research to define a buildable v1 of a personal grocery shopping agent. The agent lives in a group chat with you and your girlfriend, learns preferences over time, assists with meal planning, and handles order execution with minimal friction.

**Core insight from research**: The infrastructure exists—Mem0 for memory, LangGraph for state management, Playwright for UK grocery scraping, recipe-scrapers for NYT Cooking. The challenge is integration and UX, not invention.

**Core Philosophy**:
- **Memory matters**: The agent should get smarter about your preferences with each interaction, not ask the same questions repeatedly
- **Minimal friction**: Default to executing on established patterns; only seek approval for genuinely new decisions
- **Conversational, not transactional**: Feels like chatting with a helpful friend who knows your habits, not filling out forms

---

## Architecture Decision: Telegram + Claude Code

### Why Telegram as the Chat Platform

After weighing options (iMessage, WhatsApp, Slack, Discord, custom web app), **Telegram** emerges as the optimal choice for v1:

| Factor | Telegram | Alternatives |
|--------|----------|--------------|
| Bot API | Official, well-documented, free | WhatsApp Business API requires approval; iMessage has no API |
| Group chat support | Native, both users can participate | Same |
| Rich formatting | Markdown, inline keyboards, buttons | Limited in SMS/iMessage |
| Media support | Photos of receipts, shopping lists | Same |
| Notification control | Granular, respects Do Not Disturb | Same |
| Authentication | Bot tokens, no complex OAuth | WhatsApp requires business verification |
| Real-time | Webhooks or long-polling | Same |

**Telegram-specific UX features we'll use**:
- **Inline keyboards**: Quick approval buttons ("✓ Approve" / "✗ Skip" / "Edit")
- **Reply threading**: Keep conversations organized
- **Pinned messages**: Current week's meal plan, shopping list
- **Message editing**: Agent updates status in-place rather than spamming

### Runtime: Claude Code with MCP Servers

The agent runs as a **Claude Code instance** with the following MCP servers:

```
┌────────────────────────────────────────────────────────────────┐
│                     Claude Code Runtime                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  CLAUDE.md (hierarchical memory)                            │  │
│  │  ├─ preferences.md (product states, dietary restrictions)  │  │
│  │  ├─ household.md (staples, budget, store preferences)      │  │
│  │  ├─ history.md (past orders, recipe feedback)              │  │
│  │  └─ users/ (individual preference files)                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  MCP Servers:                                                    │
│  ┌─────────────┐  ┌───────────────┐  ┌──────────────┐         │
│  │  Telegram   │  │   Playwright  │  │  NYT Cooking │         │
│  │     Bot     │  │   (Tesco +    │  │  (Phase 2)   │         │
│  │             │  │    Ocado)     │  │              │         │
│  └─────────────┘  └───────────────┘  └──────────────┘         │
└────────────────────────────────────────────────────────────────┘
```

---

## Memory Architecture: CLAUDE.md

### Hierarchical Context Files

```yaml
# preferences.md - Product knowledge base
products:
  oat_milk:
    status: "staple"  # unknown → trial → approved → staple → disliked
    brand: "Oatly Barista"
    frequency: "weekly"
    context: ["coffee", "cereal", "cooking"]
    price_sensitivity: "medium"  # willing to pay for quality
    shopping_method: "delivery"
    substitution_rules:
      acceptable: ["Oatly Whole", "Minor Figures"]
      avoid: ["Alpro", "supermarket own-brand"]
    household_consensus: true  # both users like it
    last_purchased: "2025-01-06"
    
  harissa_paste:
    status: "approved"
    brand: "Belazu Rose Harissa"
    context: ["chicken dishes", "roasted vegetables"]
    user_preferences:
      alex: "loves it"
      girlfriend: "loves it"
      
  almond_butter:
    status: "staple"
    user_preferences:
      alex: "crunchy"
      girlfriend: "smooth"
    resolution: "buy both in rotation"

# household.md - Shared household context
staples:
  always_have:
    - oat_milk: { brand: "Oatly Barista", reorder_after_weeks: 1 }
    - eggs: { type: "free range", reorder_after_weeks: 1 }
    - sourdough: { source: "farmers market preferred" }
    - coffee_beans: { brand: "Rave Coffee", reorder_after_weeks: 3 }
    - cherry_tomatoes: { always_fresh: true, quantity: "2 packs" }
    - greek_yogurt: { brand: "Fage Total 0%" }

budget:
  typical_weekly_spend: 90
  variance_threshold:
    notify_at: 0.10  # 10% over
    confirm_at: 0.25  # 25% over
    review_at: 0.50   # 50% over

stores:
  online_delivery:
    - ocado:
        preferred_for: ["pantry items", "packaged goods"]
    - tesco:
        preferred_for: ["general groceries", "proteins"]
        supports_pickup: true
  offline:
    farmers_market:
      day: "Saturday"
      items: ["bread", "seasonal veg", "eggs when available"]
    butcher:
      items: ["meat for weekend recipes"]
  
delivery:
  preferred_day: "Thursday"
  preferred_window: "6-7pm"
  
shopping_preferences:
  produce_selection: "in_store"  # User prefers to pick out produce themselves
  learned_preferences:
    - category: "fresh_produce"
      method: "in_store_pickup"
    - category: "pantry"
      method: "delivery"

# history.md - Learning from past behavior
order_history:
  - date: "2025-01-06"
    store: "Ocado"
    total: 87.50
    items_count: 42
    new_items: ["harissa_paste", "fancy_crackers"]
    
recipe_feedback:
  - recipe: "Crispy Gnocchi with Brown Butter"
    saved: true
    cooked: false
    reason: "too many unfamiliar ingredients (6+)"
    learning: "prefer 2-3 new ingredients maximum"
    
cooking_patterns:
  weeknight_time_limit: 30  # minutes
  weekend_flexibility: true
  adventurous_tolerance: "medium"
  complexity_sweet_spot: "intermediate techniques ok, not advanced"
  
meal_planning_reality:
  aspirational_vs_actual_gap: "moderate"
  typical_completion_rate: 0.70  # cooks 70% of planned meals
  common_skip_reasons: ["ran out of time", "ate out", "used leftovers instead"]

# users/alex.md - Individual preferences
preferences:
  dietary: []
  dislikes: ["pork", "overly sweet desserts"]
  cooking_style: "experimental on weekends, quick on weekdays"
  
# users/girlfriend.md - Individual preferences  
preferences:
  dietary: []
  dislikes: ["pork", "blue cheese"]
  cooking_style: "prefers reliable recipes"
```

### Memory Attributes Detail

Each product tracked with:
- **Status**: unknown, trial, approved, staple, disliked
- **Frequency**: how often it's purchased
- **Context**: which meals it's associated with
- **Household consensus**: individual preferences if they differ
- **Price sensitivity**: willing to pay for quality on this item?
- **Substitution rules**: acceptable alternatives
- **Shopping method preference**: delivery vs. in-store pickup

Meal planning intelligence learns:
- **Cooking effort tolerance**: varies by day of week
- **Ingredient adventure tolerance**: how many new ingredients in one recipe is too many
- **Recipe complexity sweet spot**: detailed techniques you enjoy vs. avoid
- **Cuisine preferences**: patterns in what you actually cook vs. save for later
- **Portion preferences**: how much you typically scale recipes
- **Leftover strategy**: whether you like planned leftover meals

Shopping pattern intelligence understands:
- **Typical basket size**: expected spend range
- **Stock-up items**: things you buy in bulk occasionally vs. weekly
- **Store preferences**: which stores for which categories
- **Delivery vs. pickup preferences**: which items you prefer to select yourself
- **Delivery timing**: preferred delivery windows
- **Budget flexibility**: when to optimize for cost vs. convenience

---

## Store Integration Strategy

### Unified Browser Automation Approach

**All grocery stores use Playwright for automation** - single consistent approach:

#### Why This Works
Running locally (Claude Code on your machine) means:
- ✓ Residential IP (no datacenter bot detection)
- ✓ Real browser fingerprint (appears as normal user)
- ✓ Your actual login sessions (totally legitimate)
- ✓ Can run headless or visible for debugging

#### Core Pattern: Session Persistence

```python
from playwright.sync_api import sync_playwright

# ONE-TIME SETUP: Interactive login
def setup_store_auth(store_name, url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Visible for setup
        context = browser.new_context()
        page = context.new_page()
        
        page.goto(url)
        # User manually logs in, handles 2FA, etc.
        input("Press Enter after you've logged in...")
        
        # Save authenticated session
        context.storage_state(path=f"{store_name}_auth.json")
        print(f"✓ {store_name} session saved")

# WEEKLY AUTOMATION: Reuse saved session
def place_order(store_name, items):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            storage_state=f"{store_name}_auth.json"
        )
        page = context.new_page()
        
        # Navigate to store
        page.goto(f"https://www.{store_name}.com")
        
        # Add items to cart
        for item in items:
            page.fill("#search", item["name"])
            page.click("#search-button")
            page.click(f"[data-product-id='{item['id']}'] .add-to-basket")
        
        # Checkout
        page.goto(f"https://www.{store_name}.com/checkout")
        # Complete checkout flow...
        
        # Update session if needed
        context.storage_state(path=f"{store_name}_auth.json")
```

### Store-Specific Implementation

#### Tesco
- **Product search**: Hybrid approach - Tesco API for product name → product ID lookup (5x faster), browser for actual pricing/availability
- **Cart & checkout**: Playwright automation
- **In-store pickup**: Generate organized lists by section/aisle
- **Session handling**: Clubcard login persists via `storage_state`
- **Code pattern**:
```python
# Fast product lookup via API
from tesco import Tesco
tesco_api = Tesco(api_key=os.getenv('TESCO_API_KEY'))

def add_to_cart(product_name):
    # API: Fast product ID lookup
    results = tesco_api.search(product_name, limit=3)
    product_id = results[0]['id']
    
    # Browser: Navigate and add (gets real-time price/availability)
    page.goto(f"https://www.tesco.com/groceries/product/{product_id}")
    page.click("[data-auto='add-button']")
```

#### Ocado
- **Full browser automation**: Search, add to cart, checkout
- **No special measures needed**: Running locally bypasses Akamai concerns
- **Session handling**: Login once, reuse indefinitely
- **Anti-bot resilience**: Natural browsing patterns (random delays between actions)

#### Waitrose (Phase 5)
- Same Playwright pattern as Tesco/Ocado
- Add when needed

### In-Store Pickup Lists

For items users prefer to select themselves (produce, etc.):
- Generate organized shopping list by section/aisle
- Track which categories users prefer in-store vs. delivery
- Learn from "order everything but X" patterns
- Provide timing suggestions based on store hours

**Example output**:
```
🛒 Tesco In-Store Pickup List

Produce Section:
• Cherry tomatoes - 2 packs
• Red pepper - 1
• Broccolini - 1 bunch

Dairy Section:
• Greek yogurt - Fage Total 0%

Bakery:
• Sourdough (if available)
```

### Offline Lists (Always works)

For farmers market, butcher:
- Generate formatted message with categorized items
- Can be forwarded/screenshotted as needed
- No technical integration required

---

## Recipe Integration (Phase 2.0)

**Note**: Recipe integration is deferred to v2. When implemented, we'll use logged-in session scraping (same pattern as grocery stores - legitimate, using your own credentials).

### NYT Cooking Flow (Future)

```python
from recipe_scrapers import scrape_me
from ingredient_parser import parse_ingredient

def get_recipe(url):
    scraper = scrape_me(url)
    return {
        "title": scraper.title(),
        "time": scraper.total_time(),
        "ingredients": [parse_ingredient(i) for i in scraper.ingredients()],
        "instructions": scraper.instructions(),
        "image": scraper.image()
    }

def recipe_to_shopping_list(recipe, pantry_inventory):
    shopping = []
    for ingredient in recipe["ingredients"]:
        if not in_pantry(ingredient, pantry_inventory):
            shopping.append({
                "item": ingredient.name,
                "quantity": ingredient.amount,
                "unit": ingredient.unit,
                "recipe_source": recipe["title"]
            })
    return shopping
```

### Recipe Recommendation Logic

The agent filters NYT Cooking suggestions by:
1. **Time**: Weeknight ≤30min, weekend flexible
2. **Complexity**: Max new ingredients per recipe (learned, starts at 3)
3. **History**: Recipes rated positively, similar cuisine patterns
4. **Seasonality**: Prioritize in-season ingredients
5. **Overlap**: Prefer recipes that share ingredients (reduce waste)
6. **Leftover usage**: If user mentions ingredients to use up, weight heavily

---

## Proactive Behavior System

### Scheduled Triggers (APScheduler)

```python
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()

# Meal planning prompt (Tuesday evening before Friday shop)
scheduler.add_job(
    prompt_meal_planning,
    'cron',
    day_of_week='tue',
    hour=19,  # Tuesday 7 PM
    args=[chat_id]
)

# Mid-week top-up check (only if no order placed yet)
scheduler.add_job(
    check_if_order_needed,
    'cron',
    day_of_week='thu',
    hour=9,  # Thursday 9 AM
    args=[chat_id]
)

# Post-delivery feedback request (Sunday after Friday delivery)
scheduler.add_job(
    request_feedback,
    'cron',
    day_of_week='sun',
    hour=11,  # Sunday 11 AM
    args=[chat_id]
)
```

### Threshold-Based Alerts

```python
def check_staple_levels(household):
    for staple in household.staples:
        last_ordered = get_last_order_date(staple)
        reorder_after = staple.reorder_after_weeks * 7
        
        if days_since(last_ordered) >= reorder_after - 3:  # 3-day buffer
            send_message(
                f"You're probably running low on {staple.name} - "
                f"it's been {weeks_since(last_ordered)} weeks since you last ordered. "
                f"Want me to add it to this week's shop?"
            )
```

---

## Approval Workflow

### Smart Auto-Approval Rules

An item is **auto-approved** if:
- Product state is APPROVED or STAPLE
- Same brand/variant as previously purchased
- Quantity within 50% of typical purchase
- Total order within 10% of typical budget

An item **requires approval** if:
- Product state is UNKNOWN (never bought before)
- Product state is TRIAL (bought once, needs confirmation)
- Substitution (usual item unavailable)
- Unusually expensive (>£15 per item OR >2x typical price)
- Quantity significantly different from normal (>50% variance)
- Budget variance >10% overall

### Approval UX Patterns

**Telegram inline keyboards**:
```python
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

buttons = [
    [InlineKeyboardButton("✓ Approve", callback_data="approve")],
    [InlineKeyboardButton("✗ Skip", callback_data="skip")],
    [InlineKeyboardButton("Edit", callback_data="edit")]
]
```

**Example approval message**:
```
New items need approval:
• Belazu Rose Harissa (£3.20) - you haven't tried this before
• Fancy crackers (£4.50) - [girlfriend] added these

Auto-approved (42 items, £84.30):
✓ All your usual staples
✓ Ingredients for this week's meals

[✓ Approve new items] [✗ Skip both] [Review list]
```

---

## Edge Cases & Nuanced Handling

### Handling Disagreements Between Users

When you and your girlfriend have different preferences:
- **Track individual preferences separately** in user-scoped CLAUDE.md files
- **Ask for clarification when conflict arises**: "I see Alex said crunchy and Sarah said smooth - should I get both?"
- **Learn compromise patterns**: "Got it, you each have your own jar" or "We alternate each week"
- **Maintain "his choice" vs "her choice" variants** where appropriate

**Example conversation**:
```
Agent: Building this week's list - I see you're out of almond butter. 
      Do you want the crunchy or smooth?

Alex: Crunchy

Girlfriend: No way, smooth

Agent: Noted that you prefer different types. Should I:
      1. Get both (small jars)?
      2. Alternate each shop?
      3. One of you wins this battle?

Girlfriend: Just get both, we go through it anyway

Agent: Both it is. Saving this preference - you like crunchy, she likes smooth.
```

### Availability & Substitution Issues

When preferred items aren't available:
- **Suggest substitutions based on past successful swaps**: "Your usual sourdough is out - last time we got the Bertinet bakery one instead and you liked it"
- **Explain the reasoning**: "Similar protein content, same brand family"
- **Always ask before substituting** unless pre-approved for that swap
- **Learn from accepted vs. rejected substitutions**: Build substitution rules over time

**Example conversation**:
```
Agent: Heads up - your usual sourdough from Ocado is out of stock 
      for Thursday delivery.

      Options:
      1. Different sourdough (Bertinet bakery, £3.20 - similar style)
      2. Skip it and get from farmers market Saturday instead
      3. Switch to Tesco order where it's available

      You usually get this from farmers market anyway - want to just 
      skip it this time?

User: Yeah skip it, we'll grab it Saturday

Agent: Removing from Ocado order. I'll keep it on the farmers market list.
```

### Budget Variance Handling

When orders exceed typical spending:
- **Flag the increase with explanation**: Show exactly what caused it
- **Offer cost-cutting suggestions**: "Could swap the lamb for chicken breast and save £18"
- **Learn which categories you're flexible vs. firm on**: Some weeks you splurge on protein, some you economize on snacks
- **Maintain "splurge weeks" vs "tight weeks" modes**: Recognize patterns like "month-end = careful" or "pre-guests = splurge"

**Example conversation**:
```
Agent: This week's order is coming to £124, about £35 more than your 
      usual ~£90.

      Main reasons:
      • The lamb shoulder (£28)
      • Restocking on olive oil and coffee beans
      • Those fancy crackers your girlfriend added

      Want me to adjust anything, or is this fine for a bigger shop?

User: That's fine, we knew the lamb was pricey

Agent: Order approved then. Placing with Ocado now.
```

### Meal Plan Changes & Reality Gap

When plans change mid-week:
- **Adjust future suggestions based on what you actually cooked**: Not what you planned
- **Don't nag about unused ingredients**: Recognize that plans change
- **Learn the gap between aspirational and realistic cooking**: If you plan 5 elaborate meals but cook 3 simple ones, adjust recommendations
- **Suggest rescue meals for perishables about to expire**: "The chicken from Tuesday's missed meal expires tomorrow - want a quick recipe for tonight?"

**Example conversation**:
```
User: We didn't end up making the curry last night, probably won't get to it

Agent: No problem. The curry paste and coconut milk will keep. Want me to 
      suggest it again in a couple weeks, or skip it for a while?

User: Suggest it again, we just ran out of time

Agent: Will do. The chicken for it is still good through tomorrow if you 
      change your mind.
```

### Flexible Shopping Method Splitting

When you want to split between delivery and in-store:
- **Intelligently splits the list based on learned preferences**: Knows you like picking produce yourself
- **Remembers which categories you prefer to pick out yourself**: Fresh items, bakery, certain produce
- **Provides organized in-store shopping list** by section/aisle
- **Can adjust for specific week circumstances**: "We're going to Tesco Saturday anyway so let's pick up more there"

**Example conversation**:
```
Agent: Shopping list ready for this week - looks like 52 items total. 
      Should I set up delivery for everything, or do you want to pick 
      anything up yourself?

Girlfriend: Order everything but the produce, we'll pick that out in store

Agent: Got it. I'll split it up:

      📦 Tesco delivery (Thu 6-7pm)
      All pantry items, proteins, dairy - 45 items
      Total: £78.90 (delivery fee: FREE)

      🛒 For you to pick up at Tesco
      Organized by section:
      • Cherry tomatoes (2 packs)
      • Peppers (red, yellow)
      • Broccolini
      • Green beans (thin)
      • Lettuce (for wraps)
      • Kale
      • Red onion

      When are you thinking of going?

Alex: Probably Saturday morning

Agent: I'll place the delivery order now and send you the in-store list 
      for Saturday. The delivery items will arrive Thursday, so the 
      produce will be fresh when you pick it up Saturday.

      Want me to remember that you prefer picking out produce yourself 
      for future orders?

Girlfriend: Yes please

Agent: Saved. From now on I'll default to delivery for packaged goods 
      and give you the option to pick out fresh produce yourself.
```

---

## UX Communication Patterns

### Conversation Initiation Styles

The agent uses different tones for different contexts:

**Scheduled check-in (Tuesday evening)**:
> It's Tuesday - want to plan meals for the week? I can look at what you might have left over and suggest some ideas.

**Proactive alert (staple running low)**:
> Quick heads up: it's been 3 weeks since you ordered coffee beans. Should I add your usual to this week's shop?

**Responding to user trigger**:
> User: "we should probably shop soon"
> Agent: Sure. Do you want to do a full meal plan, or just top up on essentials this week?

**Post-delivery feedback (Sunday morning)**:
> How was everything from Thursday's delivery? Anything you want to rate?
> - The new harissa paste
> - Those fancy crackers
> [Rate items] [Everything was fine] [Issue with something]

### Handling Ambiguity

When the agent isn't sure:
- **Ask once, specifically**: "Do you mean the Tesco own-brand oat milk or the Oatly Barista?"
- **Offer defaults**: "I'll assume the usual Oatly unless you say otherwise"
- **Learn from responses**: Store the clarification for next time

### More Conversation Examples

#### Initial Onboarding
```
Agent: Hey! I'm here to help with grocery shopping. Let me learn a bit 
      about how you two like to eat and shop.

      First - do either of you have any allergies or foods you 
      absolutely avoid?

Users: No allergies. We don't eat pork though.

Agent: Got it, no pork. 

      I can see you've ordered from Ocado and Tesco before. I'm pulling 
      those order histories now to understand what you typically buy. 
      While I do that - are there any staples you always want in the 
      house? Things like milk, eggs, bread, coffee - items where running 
      out would be annoying?

Users: Always need oat milk, eggs, good coffee beans, sourdough bread, 
      cherry tomatoes, bananas, and greek yogurt.

Agent: Adding those as staples. How often do you typically shop for 
      groceries - weekly, twice a week?

Users: Usually once a week, sometimes we top up mid-week if we need 
      fresh stuff.

Agent: Makes sense. Last thing - when you're meal planning, do you prefer 
      recipes that are quick weeknight meals, or are you happy to spend 
      time on more involved cooking?

Users: Depends on the day. Weeknights we want 30 minutes max. Weekends 
      we'll do something more interesting.

Agent: I can work with that. I'll learn your preferences as we go. Ready 
      to start helping with your next shop whenever you need it.
```

#### Preference Learning Check-in
```
Agent: Quick feedback from last week's shop - how were these new items?
      • The Belazu rose harissa (you used it in the chicken recipe)
      • Rude Health granola
      • That aged cheddar from the deli counter

Girlfriend: Harissa was amazing, definitely get again. Granola was fine 
           but not worth the price. Cheddar was good.

Agent: Got it:
      ✓ Rose harissa → approved
      ~ Granola → will find a better value option
      ✓ Aged cheddar → approved

      Thanks!
```

#### Mid-week Top-up Request
```
User: Can you add spinach and more eggs to a quick order? We're running low

Agent: Quick Tesco order:
      • Baby spinach (200g bag, your usual)
      • Free-range eggs (dozen, your usual brand)

      Total: £4.85. Earliest delivery: tomorrow 1-2pm. 

      Sound good?

User: Yes please

Agent: Ordered. Tesco order #7734251. Arrives tomorrow 1-2pm.
```

#### Proactive Staple Alert
```
Agent: You're probably running low on coffee beans - it's been 3 weeks 
      since you last ordered them. Want me to add them to this week's shop?

User: Yes good catch

Agent: Added your usual Rave Coffee beans.
```

#### Recipe Feedback Learning
```
Agent: I noticed you saved that crispy gnocchi recipe last week but 
      didn't add it to your meal plan. Too many new ingredients? Not 
      the right vibe?

Girlfriend: It looked good but needed like 6 things we don't normally have

Agent: Got it - I'll suggest recipes with fewer new ingredients, maybe 
      2-3 max. Does that sound better?

Girlfriend: Yeah that's the sweet spot

Agent: Adjusting my recommendations. Thanks for the feedback.
```

#### Weekend vs Weeknight Learning
```
Agent: Planning next week - I see Tuesday is clear on your calendar. 
      That's usually a weeknight, but you have more time. Want a more 
      involved recipe that night, or keep it quick?

User: Keep it quick, we're tired Tuesdays

Agent: Noted - Tuesdays stay quick even when you have time.
```

### Error and Edge Case Communication

**Store unavailability**:
> Ocado's website is being slow - I'll try again in 10 minutes. Want me to switch to Tesco for this order instead?

**Budget exceeded**:
> This week's coming to £124, about £35 more than usual. That's mainly the lamb shoulder (£28) and restocking olive oil. Fine to proceed, or want me to adjust?

**Both users respond differently**:
> I see Alex said crunchy almond butter and Sarah said smooth. Should I get both in small jars, or alternate each week?

---

## Success Metrics

You'll know this is working when:
- Shopping requires **less than 5 minutes** of your active attention per week
- You rarely think **"why did we buy this?"** when unpacking
- New recipe suggestions actually sound appealing
- The agent handles **90%+ of approvals automatically**
- You naturally chat with it about food without it feeling like a task
- Your girlfriend independently uses it without your translation
- It catches staples running low **before you notice**
- Budget stays consistent week-to-week with predictable variance only for intentional splurges
- You stop thinking about "what's for dinner this week" as a stressful question

---

## MVP Feature Scope

### Must Have (Core v1)

| Feature | Technical Approach | Complexity |
|---------|-------------------|------------|
| Telegram group chat | python-telegram-bot library | Low |
| Memory & preferences | Hierarchical CLAUDE.md files | Low |
| Product state tracking | YAML persistence (unknown→trial→approved→staple) | Low |
| Approval workflow | Telegram inline keyboards | Low |
| Order placement (Tesco & Ocado) | Playwright browser automation (Tesco API + browser hybrid) | High |
| **Delivery slot flexibility** | Browser-based slot querying, nearest available default, multi-option presentation | Medium |
| **Budget variance warnings** | Order history analysis with threshold alerts (10%/25%/50%) | Low |
| In-store pickup lists (Tesco) | Message formatting + section mapping | Medium |
| Offline lists (farmers market) | Message formatting | Low |
| **Order-pattern inventory tracking** | Consumption pattern detection from order frequency | Low |

### Should Have (Fast Follow)

| Feature | Technical Approach | Complexity |
|---------|-------------------|------------|
| Proactive staple alerts | APScheduler with consumption tracking | Low |
| Substitution handling | Basic fuzzy matching in code | Low |
| Individual preference tracking | User-scoped CLAUDE.md | Low |
| Delivery vs. pickup learning | Pattern detection in preferences | Medium |

### Nice to Have (v2)

- **Recipe integration** (NYT Cooking via logged-in scraping)
- Mem0 for semantic search and learning
- Calendar integration for meal timing
- Leftover ingredient suggestions  
- Photo-based inventory tracking
- Nutritional tracking
- Multi-household support

---

## Implementation Phases

### Phase 1: Foundation (Weeks 1-2)

1. Set up Telegram bot with group chat
2. Create CLAUDE.md file structure
3. Build basic conversation handlers
4. **Browser automation setup (Playwright)**
   - One-time interactive login for Tesco & Ocado
   - Session persistence to `*_auth.json` files
   - Test order placement on both stores
5. Manual shopping list generation

**Deliverable**: Telegram bot working, can have conversations, browser automation tested

### Phase 2: Memory & Product Tracking (Weeks 3-4)

1. Build product state machine (unknown → trial → approved → staple)
2. Implement preference learning loop
3. User-scoped CLAUDE.md files for individual preferences
4. Feedback collection after deliveries
5. Budget tracking basics

**Deliverable**: Agent remembers preferences, products have states, learns from feedback

### Phase 3: Store Automation (Weeks 5-7)

1. **Unified Playwright automation for Tesco & Ocado**
   - Tesco: API for product search (fast ID lookup) + browser for cart/checkout
   - Ocado: Pure browser automation (search, cart, checkout)
   - Session management and refresh logic
   - **Delivery slot handling** (full implementation):
     - Query available delivery slots via browser
     - Default to "nearest available" slot
     - Present 3 options when user requests choices
     - Handle user-specified delivery days ("deliver on Saturday")
     - Calendar conflict awareness
2. In-store pickup list generation (Tesco)
3. Offline list formatting (farmers market, butcher)
4. Error handling for captchas, session expiry, sold-out items
5. **Budget variance warnings** with threshold-based alerts

**Deliverable**: Can place actual orders on Tesco and Ocado with full delivery flexibility, generates in-store and offline lists, budget monitoring active

### Phase 4: Intelligence (Weeks 8-10)

1. Proactive scheduling system (APScheduler)
2. Smart approval workflow (auto-approve vs. ask)
3. Budget variance warnings
4. Substitution handling
5. Multi-user preference conflict resolution

**Deliverable**: Agent initiates conversations, handles approvals intelligently, manages budget

### Phase 5: Polish (Weeks 11-12)

1. Additional stores if desired (Waitrose) using same Playwright pattern
2. Edge case handling and resilience
3. Delivery vs. in-store preference learning
4. Performance optimization
5. **Recipe integration (if time permits)** - logged-in NYT Cooking scraping

**Deliverable**: Production-ready v1

---

## Security & Privacy

### Credential Management

- Store OAuth tokens encrypted at rest
- Use system keychain for sensitive data
- Never log credentials or full order details
- Session tokens with auto-refresh

### Data Retention

- Chat history: 90 days rolling
- Order history: Indefinite (needed for learning)
- Preference data: Until explicitly deleted
- Session tokens: 30 days with refresh

### Access Control

- Only designated Telegram accounts can interact
- Admin commands require specific user IDs
- Order placement requires explicit approval each time

---

## Decisions Made

1. ✓ **Chat Platform**: Telegram (official API, rich UI features)
2. ✓ **Runtime**: Claude Code with MCP servers
3. ✓ **Memory**: CLAUDE.md files only for v1 (Mem0 in v2)
4. ✓ **Store Integration**: Unified Playwright automation - hybrid Tesco (API + browser), pure browser for Ocado
5. ✓ **Recipe Integration**: Deferred to v2 (with logged-in scraping when implemented)
6. ✓ **Proactive Scheduling**: APScheduler - Tuesday meal planning, Thursday check-in, Sunday feedback
7. ✓ **Multi-User**: User-scoped CLAUDE.md files
8. ✓ **Order Approval**: Always required (human-in-the-loop)
9. ✓ **Delivery Flexibility**: Full dynamic delivery in v1 - nearest available, custom slots, multi-option presentation
10. ✓ **Budget Handling**: Warning with threshold-based escalation (10-25% FYI, 25-50% confirm, 50%+ review)
11. ✓ **Inventory**: Order-pattern learning from history (no photo scanning)

---

## Finalized Decisions

1. **Inventory tracking**: Manual "we're out of X" messages for v1. However, track consumption *patterns* from order history - if you order milk weekly for 8 weeks then skip 2, agent alerts "it's been 3 weeks since milk - need it this time?" No photo scanning required.

2. **Budget strictness**: Warning only with threshold-based escalation:
   - 10-25% over: Simple FYI in order summary
   - 25-50% over: "This week's £135, about £45 more than usual - mainly X and Y. Should I place it?"
   - 50%+ over: "This seems unusually high - £165 vs typical £90. Want me to review the list with you before placing?"

3. **Delivery flexibility**: Full dynamic delivery in v1:
   - Default: "Nearest available" slot unless user specifies otherwise
   - User can request specific day: "deliver on Saturday"
   - User can request options: "show me 3 delivery slots"
   - Agent checks available slots via browser automation and presents choices
   - Handles scheduling conflicts: "we're away next Thursday"

4. **Farmers market handling**: List only for v1. In v2, consider passive learning when users mention "we got X at market."

5. **Product search method**: Hybrid approach for speed:
   - Tesco: API for product name → product ID lookup (fast), browser for cart/checkout/pricing
   - Ocado: Browser for everything (no API available)
   - This gives 5x faster product search while maintaining single automation approach for checkout

6. **Notification schedule**: Multiple per week aligned with Friday shopping pattern:
   - **Tuesday 7pm**: "Want to plan meals for this week?"
   - **Thursday 9am**: "Any top-ups needed?" (only if no order placed yet)
   - **Sunday 11am**: "How was Friday's delivery?" (post-delivery feedback)
   - **Opportunistic**: When staple 3+ weeks old, before calendar events, when user mentions food
   - **Smart suppression**: If order placed, skip Thursday check; if user says "skip this week," pause prompts until next Tuesday

---

## Next Steps

1. **You review this plan** - mark what's wrong, missing, or over-engineered
2. **Decide on open questions** above
3. **I build a functional Telegram prototype** with basic conversation flow
4. **Test with real meal planning conversations** to refine UX
5. **Add store integration** once conversation patterns are solid
