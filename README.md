# Grocery Shopper Agent

A Telegram-based personal grocery shopping agent that learns your preferences, automates order placement, and requires less than 5 minutes of your attention per week.

## Features (Planned)

- 🧠 **Smart Memory**: Learns product preferences over time (unknown → trial → approved → staple)
- ⏰ **Proactive Scheduling**: Weekly meal planning prompts, staple reorder alerts
- 🛒 **Multi-Store Support**: Tesco and Ocado automation via browser
- ✅ **Smart Approvals**: Auto-approves 90%+ of items based on learned preferences
- 💰 **Budget Intelligence**: Alerts on spending variance with helpful suggestions
- 👥 **Multi-User**: Handles separate preference profiles for household members

## Current Status: TELEGRAM BOT + OCADO = FULLY FUNCTIONAL 🎉

**Completed**:
- ✅ Project structure created
- ✅ Memory system with CLAUDE.md files (preferences, household, history)
- ✅ Pydantic models for data validation
- ✅ **Telegram bot with conversational shopping** 🆕
  - /shop command to start shopping
  - Collects items naturally through chat
  - Shows search results with prices
  - Confirmation workflow
  - Cart viewing and checkout links
- ✅ Configuration management with .env
- ✅ Browser automation setup (Playwright)
- ✅ Store authentication (Ocado session management)
- ✅ **Ocado store integration** - full shopping automation
  - Product search
  - Add to cart
  - Cart management
  - Delivery slot detection
  - All integrated with Telegram!

**Ready to Use**:
- Shop for groceries via Telegram chat
- Items automatically added to Ocado cart
- Complete checkout on Ocado.com

**Next Steps**:
- Smart product matching (learn preferred brands)
- Auto-approval for staples
- Meal planning integration
- Budget tracking and alerts

## Setup Instructions

### 1. Prerequisites

- Python 3.11–3.13 (the pinned Playwright release does not support Python 3.14)
- Telegram account
- Tesco and Ocado accounts (for Phase 3)

### 2. Installation

```bash
# Clone the repository
cd "Grocery Getter"

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (needed later for store automation)
playwright install chromium
```

### 3. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your Telegram bot token
# Get token from @BotFather on Telegram
```

The bot creates its household memory under `.claude/` on first run. That directory is intentionally ignored by Git because it can contain names, dietary preferences, order history, budgets, and other personal data.

### 4. Create Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow prompts to create your bot
4. Copy the API token
5. Add token to `.env` file as `TELEGRAM_BOT_TOKEN`

### 5. Run the Bot

```bash
python src/main.py
```

### 6. Start Shopping via Telegram!

1. Find your bot on Telegram (search by username you gave it)
2. Send `/start` to see welcome message
3. Send `/shop` to start shopping
4. Send item names one by one (e.g., "oat milk", "eggs")
5. Send `/done` when finished
6. Review results and confirm
7. Items are added to your Ocado cart!

**Quick example:**
```
You: /shop
Bot: Send me items...

You: oat milk
Bot: ✓ Added (Total: 1)

You: eggs
Bot: ✓ Added (Total: 2)

You: /done
Bot: Found Oatly £1.45, Eggs £3.25
     Proceed? [Yes] [Cancel]

You: [Tap Yes]
Bot: ✅ Added to cart! Total: £4.70
```

See [TELEGRAM_INTEGRATION.md](TELEGRAM_INTEGRATION.md) for full guide.

## Testing Ocado Integration

### 1. Set up Ocado Authentication

First, you need to log in to Ocado once to save your session:

```bash
python scripts/setup_auth.py
```

This will:
- Open a browser window
- Prompt you to log in to Ocado
- Save your authenticated session for future automation

### 2. Test Ocado Connection

Verify your Ocado session is working:

```bash
python scripts/test_store_connection.py
```

### 3. Demo Ocado Shopping Automation

Try the interactive demo to see the full shopping flow:

```bash
python scripts/test_ocado_shopping.py
```

This provides three demos:
1. **Product Search** - Search for products and see results
2. **Add to Cart** - Add multiple products to your cart
3. **Full Checkout Flow** - Complete shopping experience (DRY RUN - won't place real order)

The demo runs in **visible browser mode** so you can see exactly what's happening.

**Note**: The full checkout demo uses DRY RUN mode by default, which means it will:
- Add real items to your real Ocado cart
- Show you the cart and delivery options
- STOP before placing the actual order (for safety)
- Optionally clear the cart when done

## Project Structure

```
grocery-shopper-agent/
├── .claude/                    # Memory system (YAML files)
│                                  # Generated locally and gitignored
│   ├── CLAUDE.md              # Root context
│   ├── preferences.md         # Product states
│   ├── household.md           # Household config
│   ├── history.md             # Order history
│   └── users/                 # Individual preferences
│       └── <profile>.md
│
├── src/
│   ├── main.py                # Entry point
│   ├── bot/                   # Telegram bot logic
│   ├── memory/                # Memory management
│   ├── stores/                # Store integrations
│   │   ├── playwright_manager.py  # Browser automation manager
│   │   └── ocado_store.py    # ✅ Ocado shopping automation
│   ├── intelligence/          # Smart features (coming soon)
│   ├── scheduling/            # Proactive prompts (coming soon)
│   └── utils/                 # Configuration & logging
│
├── data/
│   ├── sessions/              # Store authentication (gitignored)
│   └── logs/                  # Application logs
│
└── scripts/                   # Utility scripts
    ├── setup_auth.py          # One-time store authentication
    ├── test_store_connection.py  # Verify saved sessions
    └── test_ocado_shopping.py # ✅ Interactive Ocado demos
```

## Development Phases

### Phase 1: Foundation (Weeks 1-2) - ✅ COMPLETE
- ✅ Telegram bot setup
- ✅ Browser automation setup (Playwright)
- ✅ Basic conversation flow

### Phase 2: Memory & Product Tracking (Weeks 3-4) - ✅ COMPLETE
- ✅ Product state machine (schemas defined)
- ✅ Preference learning structure
- ⏳ Feedback collection (integration pending)

### Phase 3: Store Automation (Weeks 5-7) - 🔄 IN PROGRESS (Ocado Complete)
- ⏸️  Tesco integration (deferred)
- ✅ **Ocado integration (browser automation WORKING)**
  - ✅ Product search
  - ✅ Add to cart
  - ✅ Cart management
  - ✅ Delivery slot selection
  - ✅ Order placement with dry-run safety
- ⏳ Shopping list generation
- ⏳ Telegram bot integration

### Phase 4: Intelligence (Weeks 8-10)
- Smart approval engine
- Proactive scheduling
- Budget tracking

### Phase 5: Cloud Deployment (Weeks 11-12)
- Dockerization
- Cloud deployment (AWS/GCP)
- Monitoring & error handling

## Commands

- `/start` - Initialize the bot
- `/help` - Show available commands
- `/status` - Show current configuration and memory state

## Memory System

The agent uses hierarchical YAML files for memory:

- **preferences.md**: Product states, brands, substitution rules
- **household.md**: Staples, budget, store preferences
- **history.md**: Order history, cooking patterns, learning
- **users/*.md**: Individual household-member preferences

Files are human-readable and can be manually edited if needed. Keep the `.claude/` directory private: it is runtime data, not project source.

## Contributing

This is an experimental personal project. Issues and focused pull requests are welcome, but retailer website changes may break the browser automation without notice.

## License

No license has been granted. Copyright remains with the project owner.
