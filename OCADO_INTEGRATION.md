# Ocado Integration - Complete

## Overview

The Ocado integration is now **fully functional** and provides automated grocery shopping through browser automation. This document explains what's working, how to use it, and what's next.

## What's Working ✅

### 1. Authentication & Session Management
- One-time interactive login via `setup_auth.py`
- Session persistence (stays logged in across automation runs)
- Automatic session refresh when needed
- Runs locally using your real Ocado account (legitimate, not scraping)

### 2. Product Search
- Search Ocado's catalog by product name
- Returns top matching results with:
  - Product name
  - Price
  - Product ID
  - Image URL
- Handles multiple result formats (Ocado's UI variations)

### 3. Cart Management
- Add products to cart by name
- Specify quantities
- View cart contents with items, prices, and totals
- Clear cart programmatically

### 4. Checkout Flow
- Navigate to checkout
- Fetch available delivery slots (with date, time, price)
- Select specific delivery slot
- Place order with **dry-run safety mode** (stops before final confirmation)

### 5. Safety Features
- **Dry-run mode by default** - never places order without explicit confirmation
- Human-like delays between actions (avoid bot detection)
- Stealth browser settings (hides automation markers)
- Session-based authentication (no credentials in code)

## How to Use

### Initial Setup

1. **Install dependencies** (if not already done):
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Authenticate with Ocado** (one-time):
   ```bash
   python scripts/setup_auth.py
   ```
   - Opens browser
   - Log in manually
   - Session saved to `data/sessions/ocado_auth.json`

3. **Verify it works**:
   ```bash
   python scripts/test_store_connection.py
   ```

### Interactive Demo

Run the demo script to try all features:

```bash
python scripts/test_ocado_shopping.py
```

**Demo Options:**
1. **Product Search** - Search for any product and see results
2. **Add to Cart** - Build a shopping cart with multiple items
3. **Full Checkout Flow** - Complete shopping experience (DRY RUN)

The demo runs in **visible mode** so you can watch the automation happen.

### Programmatic Usage

Use the `OcadoStore` class in your code:

```python
from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore

with PlaywrightManager(headless=True) as pm:
    browser, context, page = pm.create_context(store_name="ocado")

    ocado = OcadoStore(pm)

    # Search for products
    products = ocado.search_product(page, "oat milk")

    # Add to cart
    ocado.add_to_cart(page, "oat milk", quantity=2)
    ocado.add_to_cart(page, "eggs")

    # View cart
    cart = ocado.view_cart(page)
    print(f"Total: {cart['total']}")

    # Get delivery slots
    slots = ocado.get_delivery_slots(page)

    # Select first available slot
    ocado.select_delivery_slot(page, slot_index=0)

    # Place order (dry run for safety)
    result = ocado.place_order(page, dry_run=True)
    print(result['message'])
```

## Architecture

### Components

1. **PlaywrightManager** (`src/stores/playwright_manager.py`)
   - Manages browser instances
   - Handles session persistence
   - Provides stealth features (hide automation markers)
   - Human-like delay simulation

2. **OcadoStore** (`src/stores/ocado_store.py`)
   - Product search logic
   - Cart operations (add, view, clear)
   - Checkout flow (slots, order placement)
   - Ocado-specific selectors and patterns

3. **Scripts**
   - `setup_auth.py` - One-time authentication
   - `test_store_connection.py` - Verify sessions
   - `test_ocado_shopping.py` - Interactive demos

### How It Works

```
┌─────────────────────────────────────────────────────────┐
│                    Your Computer                          │
│  ┌───────────────────────────────────────────────────┐  │
│  │  Python Script (OcadoStore)                        │  │
│  │  ├─ Uses Playwright to control browser            │  │
│  │  ├─ Loads saved session (ocado_auth.json)         │  │
│  │  └─ Sends commands: search, click, fill, etc.     │  │
│  └───────────────────────────────────────────────────┘  │
│              ↓                                            │
│  ┌───────────────────────────────────────────────────┐  │
│  │  Chromium Browser (visible or headless)           │  │
│  │  ├─ Your real Ocado session (logged in)           │  │
│  │  ├─ Navigates to ocado.com                         │  │
│  │  └─ Behaves like a normal user browsing           │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                       ↓
            ┌──────────────────┐
            │   Ocado Website   │
            │  (sees legitimate │
            │   user activity)  │
            └──────────────────┘
```

**Key Points:**
- Runs **locally** on your machine (residential IP, not datacenter)
- Uses **your real Ocado account** (completely legitimate)
- **Session-based** - stays logged in, no repeated logins
- **Browser automation** - behaves like a human using the website

## What's Next

### Short Term
1. **Integrate with Telegram bot**
   - Add `/shop` command to trigger Ocado shopping
   - Handle shopping list input via chat
   - Show cart summary in Telegram
   - Approval workflow before placing order

2. **Product matching improvements**
   - Better fuzzy matching for product names
   - Learn from past purchases (map "milk" → "Oatly Barista")
   - Handle variants (e.g., "oat milk" could be many products)

3. **Delivery slot intelligence**
   - Default to nearest available
   - Remember preferred delivery windows
   - Handle "deliver on Saturday" requests
   - Calendar integration (avoid conflict dates)

### Medium Term
4. **Error handling & resilience**
   - Retry failed searches
   - Handle out-of-stock items
   - Session expiry detection and re-auth
   - Captcha detection (pause for manual intervention)

5. **Smart approvals**
   - Auto-approve staples
   - Flag new/expensive items for approval
   - Budget variance warnings
   - Substitution suggestions

### Future
6. **Recipe integration**
   - NYT Cooking recipe scraping
   - Auto-generate shopping lists from recipes
   - Ingredient matching and optimization

7. **Multi-household**
   - Support multiple users
   - Individual preferences
   - Conflict resolution

## Known Limitations

1. **UI Selector Fragility**
   - Ocado can change their HTML structure anytime
   - Selectors may need updates if UI changes
   - Multiple fallback selectors help mitigate this

2. **Captchas & Bot Detection**
   - If Ocado suspects automation, they may show captchas
   - Running locally helps avoid this (looks like normal browsing)
   - If captcha appears, automation pauses - handle manually

3. **Delivery Slot Detection**
   - Slot extraction is based on current UI
   - May need adjustments as Ocado's checkout flow evolves
   - Works well enough for MVP, will refine based on real usage

4. **Product Matching**
   - Currently uses first search result (best guess)
   - No fuzzy matching yet
   - May pick wrong variant if search is ambiguous

## Testing Recommendations

1. **Start with Product Search**
   - Test various product names
   - See if results make sense
   - Identify any matching issues

2. **Try Add to Cart (Small List)**
   - Start with 2-3 items
   - Verify they're added correctly
   - Check cart total is reasonable

3. **Full Flow (Dry Run)**
   - Complete checkout up to final step
   - Review delivery slots
   - DO NOT place real order until confident

4. **Clear Cart After Testing**
   - Always clean up test carts
   - Use `ocado.clear_cart()` or manual cleanup

## Security & Privacy

- **No credentials stored in code** - only session tokens
- **Sessions stored locally** in `data/sessions/` (gitignored)
- **Dry-run by default** - never place order without explicit `dry_run=False`
- **Local execution** - everything runs on your machine, no cloud
- **Legitimate usage** - uses your real account, no violations

## Troubleshooting

### Session Expired
**Error:** Redirected to login page despite saved session

**Fix:**
```bash
python scripts/setup_auth.py
```
Re-authenticate and save new session.

### Product Not Found
**Error:** Search returns empty results

**Causes:**
- Product name too specific/generic
- Typo in search term
- Product not available on Ocado

**Fix:**
- Try alternative search terms
- Check product exists on Ocado website manually

### Selectors Not Working
**Error:** Cannot find elements, buttons don't click

**Cause:** Ocado changed their HTML structure

**Fix:**
- Update selectors in `ocado_store.py`
- Add to list of fallback selectors
- Report issue if widespread

### Browser Doesn't Open
**Error:** Playwright error about missing browser

**Fix:**
```bash
playwright install chromium
```

## Support

For issues, check:
1. This document first
2. Run test scripts to isolate problem
3. Check logs in `data/logs/`
4. Review Playwright output in visible mode

## Summary

**What you can do NOW:**
- ✅ Search for products on Ocado
- ✅ Add items to cart programmatically
- ✅ View cart and totals
- ✅ Select delivery slots
- ✅ Complete full shopping flow (dry run)

**What's missing:**
- ❌ Telegram bot integration
- ❌ Smart product matching
- ❌ Auto-approval logic
- ❌ Recipe integration
- ❌ Tesco integration

The **core automation works**. Now it's about building the **intelligence layer** and **user interface** (Telegram bot) to make it actually useful for your weekly shopping.

## Files Reference

- `src/stores/playwright_manager.py` - Browser automation foundation
- `src/stores/ocado_store.py` - Ocado-specific shopping logic
- `scripts/setup_auth.py` - One-time login helper
- `scripts/test_store_connection.py` - Session verification
- `scripts/test_ocado_shopping.py` - Interactive demos
- `data/sessions/ocado_auth.json` - Your saved session (gitignored)

Ready to proceed with Telegram integration or test the current implementation? 🛒
