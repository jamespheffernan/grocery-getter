# Telegram Bot Integration - Complete

## Overview

The Telegram bot is now fully integrated with Ocado shopping automation! You can add items to your Ocado cart directly from Telegram through a conversational interface.

## Features

✅ **Conversational Shopping Flow**
- `/shop` to start shopping
- Send item names one by one
- `/done` when finished
- Review search results
- Confirm to add to cart
- View cart summary
- Link to checkout on Ocado

✅ **Real-time Integration**
- Searches Ocado in real-time
- Shows best matches with prices
- Adds items to your actual Ocado cart
- Provides cart totals

✅ **Safety Features**
- Confirmation before adding items
- Can cancel anytime with `/cancel`
- Shows what it found before adding
- Dry-run mode (items added but you control checkout)

## How to Use

### 1. Start the Bot

```bash
cd "grocery-getter"
./venv/bin/python3 src/main.py
```

The bot will start polling for messages.

### 2. Find Your Bot on Telegram

Search for your bot by the username you gave it when creating with @BotFather.

### 3. Start Shopping

Send: `/shop`

The bot will respond:
```
🛒 Let's go shopping on Ocado!

Send me the items you want to buy, one per message.

Examples:
• oat milk
• eggs
• sourdough bread
• cherry tomatoes

When you're done, send /done to review and add to cart.
Send /cancel to stop shopping.
```

### 4. Add Items

Send item names, one per message:

```
You: oat milk
Bot: ✓ Added: oat milk
     Total items: 1
     Send another item, or /done when finished.

You: eggs
Bot: ✓ Added: eggs
     Total items: 2
     Send another item, or /done when finished.
```

### 5. Finish Collecting

Send: `/done`

The bot will:
1. Search Ocado for each item
2. Show you the best matches
3. Ask for confirmation

Example response:
```
🔍 Searching Ocado for 2 items...

Search Results:

✅ oat milk
   → Oatly Oat Drink Barista Edition Long Life
   → £1.45

✅ eggs
   → Ocado Large Free Range Eggs
   → £3.25

Proceed with adding these to your Ocado cart?
[✅ Yes, add to cart] [❌ Cancel]
```

### 6. Confirm

Tap **"✅ Yes, add to cart"**

The bot will:
1. Add items to your Ocado cart
2. Show you what was added
3. Provide cart total
4. Give you options

Example:
```
✅ Items Added to Cart

Successfully added:
• oat milk
• eggs

Cart Total: £4.70

What's next?
[🛒 View Full Cart] [✅ Checkout (opens Ocado)] [🏁 Done]
```

### 7. Complete Checkout

Options:
- **View Full Cart**: See all items in your cart
- **Checkout**: Get link to Ocado to complete order
- **Done**: End the shopping session

When you tap **Checkout**:
```
🌐 Ready to Checkout

Go to Ocado.com to complete your order:
https://www.ocado.com/webshop/trolley

You can:
• Review your cart
• Adjust quantities
• Select delivery slot
• Complete checkout

I've added the items for you! 🎉
```

## Commands Reference

### Shopping Commands
- `/shop` - Start a shopping session
- `/done` - Finish collecting items and review
- `/cancel` - Cancel current shopping session

### Basic Commands
- `/start` - Welcome message
- `/help` - Show all commands and usage
- `/status` - Show configuration (users, products, budget)

## Example Shopping Session

```
User: /shop
Bot: 🛒 Let's go shopping on Ocado! Send me items...

User: oat milk
Bot: ✓ Added: oat milk (Total: 1 items)

User: eggs
Bot: ✓ Added: eggs (Total: 2 items)

User: sourdough bread
Bot: ✓ Added: sourdough bread (Total: 3 items)

User: /done
Bot: 🔍 Searching Ocado for 3 items...
     [Shows results with prices]
     Proceed? [Yes] [Cancel]

User: [Taps "Yes"]
Bot: 🛒 Adding items to your Ocado cart...
     ✅ Items Added to Cart
     • oat milk
     • eggs
     • sourdough bread
     Cart Total: £7.50
     [View Cart] [Checkout] [Done]

User: [Taps "Checkout"]
Bot: 🌐 Ready to Checkout
     Go to Ocado.com to complete...
```

## Technical Details

### Architecture

```
User (Telegram)
    ↓
Telegram Bot (Python)
    ↓
ShoppingHandler
    ↓
PlaywrightManager + OcadoStore
    ↓
Ocado Website (via browser automation)
```

### Conversation States

1. **COLLECTING_ITEMS** - User sending item names
2. **CONFIRMING_ITEMS** - Showing results, awaiting confirmation
3. **REVIEWING_CART** - Items added, showing cart options

### Session Management

Each chat has its own shopping session stored in memory:
- Items list
- Products found
- Cart summary

Sessions are cleaned up when:
- User completes shopping
- User cancels
- Session times out

### Headless Mode

The bot runs Ocado automation in **headless mode** (no visible browser) for better performance. The browser runs in the background while you interact via Telegram.

## Requirements

### Environment Variables

Make sure `.env` has:
```
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
```

### Ocado Session

Must have authenticated Ocado session:
```bash
python scripts/setup_auth.py
```

This creates `data/sessions/ocado_auth.json` which the bot uses.

### Dependencies

All required packages are in `requirements.txt`:
- `python-telegram-bot` - Telegram bot framework
- `playwright` - Browser automation
- Other dependencies already installed

## Troubleshooting

### Bot not responding
1. Check bot is running: `ps aux | grep python.*main.py`
2. Check logs in terminal where bot is running
3. Verify `TELEGRAM_BOT_TOKEN` is set correctly

### "Ocado session not found"
Run the authentication setup:
```bash
python scripts/setup_auth.py
```

### Items not found
- Try more specific names ("Oatly barista" instead of "milk")
- Check item is actually available on Ocado
- Typos will cause search failures

### Cart view shows extra items
This is a known issue with cart extraction. The actual items are added correctly - you can verify by going to Ocado.com/trolley. The cart extraction sometimes picks up recommended products on the page.

## Future Enhancements

Planned improvements:
- **Smart product matching** - Remember your preferred brands
- **Auto-approval** - Skip confirmation for known staples
- **Quantity selection** - Specify quantities per item
- **Substitution handling** - Handle out-of-stock items
- **Delivery slot selection** - Choose delivery slot from Telegram
- **Budget alerts** - Warn if cart exceeds typical spend
- **Meal planning integration** - Generate shopping list from recipes

## Security & Privacy

- Bot runs locally on your machine (not cloud)
- Uses your real Ocado account (legitimate usage)
- Session tokens stored locally in `data/sessions/`
- No order placement without explicit confirmation
- Can cancel anytime before adding to cart

## Summary

**What works NOW:**
- ✅ Search Ocado products via Telegram
- ✅ Add items to your real Ocado cart
- ✅ View cart totals
- ✅ Get link to checkout
- ✅ Conversational flow

**What you need to do:**
- Complete checkout on Ocado.com
- Select delivery slot
- Finalize payment

The bot handles the tedious part (searching and adding items) - you handle the final review and payment! 🎉
