"""
Telegram bot handlers and conversation logic.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from src.memory.claude_md_manager import ClaudeMDManager
from src.memory.schemas import User, Staple

logger = logging.getLogger(__name__)


class GroceryBot:
    """Main bot class for handling Telegram interactions."""

    def __init__(self, claude_dir: str = ".claude"):
        self.memory = ClaudeMDManager(claude_dir)

        # Initialize conversation orchestrator
        from src.services.conversation_orchestrator import ConversationOrchestrator
        self.orchestrator = ConversationOrchestrator(self.memory)

        # Shopping handler for product selection UI
        from src.bot.shopping_handler import ShoppingHandler
        self.shopping_handler = ShoppingHandler()

        logger.info("GroceryBot initialized with conversational orchestrator")

    async def handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        user = update.effective_user
        chat = update.effective_chat

        logger.info(f"Start command from user {user.id} ({user.username}) in chat {chat.id}")

        # Try to identify the user
        user_id = self._identify_user(user.id, user.username)

        welcome_message = f"""👋 Welcome! I'm your grocery shopping assistant.

Just talk to me naturally! You can say things like:
• "Let's go shopping"
• "Add my staples to this week's order"
• "What's my budget looking like?"
• "Do I have items in my cart?"

I'll help you:
• 🛒 Shop on Ocado
• 📦 Track your staples
• 💰 Monitor spending
• 🧠 Remember your preferences

**Current users**: Household Member A & Household Member B

Type /help to see what I can do, or just start talking!
"""

        await update.message.reply_text(welcome_message)

    async def handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_message = """🛒 **How to Use Your Grocery Assistant**

**Just talk to me naturally!** I understand conversational requests like:

**Shopping:**
• "Let's go shopping"
• "I need oat milk, eggs, and coffee"
• "Add my staples to this week's order"
• "Actually, remove the eggs"
• "What's in my cart?"

**Staples & Tracking:**
• "What staples are due?"
• "Show me my staples"
• "Do I need to reorder anything?"

**Budget & History:**
• "What's my budget looking like?"
• "How much did I spend last week?"
• "Show recent orders"

**Product Info:**
• "What oat milk do I usually buy?"
• "Tell me about the eggs I get"

**Optional Commands** (if you prefer):
/status - See configuration
/budget - Budget details
/managestaples - Configure staples

**Pro tip:** I remember context! You can have a conversation instead of repeating yourself.

I learn your preferences over time! 🧠
"""

        await update.message.reply_text(help_message, parse_mode='Markdown')

    async def handle_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command - show current configuration."""
        household = self.memory.get_household_config()
        products = self.memory.get_all_products()
        users = self.memory.get_all_users()

        status_message = f"""📊 **Current Status**

**Users configured**: {len(users)}
"""

        for user_id, user in users.items():
            telegram_status = f"Telegram ID: {user.telegram_id}" if user.telegram_id else "Not linked"
            status_message += f"• {user_id.title()}: {telegram_status}\n"

        status_message += f"\n**Products tracked**: {len(products)}\n"

        # Show staples
        staples = self.memory.get_staples()
        if staples:
            status_message += f"\n**Staples configured**: {len(staples)}\n"
            for staple in staples[:5]:  # Show first 5
                status_message += f"• {staple.name}\n"

        # Show budget
        budget = self.memory.get_budget_config()
        if budget:
            typical_spend = budget.get("typical_weekly_spend", 90)
            status_message += f"\n**Budget**: ~£{typical_spend}/week\n"

        await update.message.reply_text(status_message, parse_mode='Markdown')

    async def handle_setpref(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /setpref command - set product preferences manually.

        Usage:
            /setpref ham avoid:nitrates brand:Finnebrogue
            /setpref milk brand:Yeo Valley size:1L organic:yes
            /setpref bread avoid:palm-oil,preservatives brand:Bertinet
        """
        from src.services.shopping_intelligence import ShoppingIntelligence

        message_text = update.message.text
        args = message_text.split()[1:]  # Skip the command itself

        if not args:
            help_text = """🔧 **Set Product Preferences**

**Usage:**
`/setpref <product> [preferences]`

**Examples:**
```
/setpref ham avoid:nitrates brand:Finnebrogue
/setpref milk brand:"Yeo Valley" size:1L
/setpref bread avoid:palm-oil,preservatives
/setpref cheese must:organic avoid:additives
```

**Preference types:**
• `avoid:X,Y` - Ingredients to avoid
• `must:X,Y` - Required attributes
• `brand:X` - Preferred brand
• `size:X` - Preferred size

**View current preferences:**
Use /status to see all configured preferences
"""
            await update.message.reply_text(help_text, parse_mode='Markdown')
            return

        # Parse product name and preferences
        product_name = args[0]
        preferences = args[1:]

        # Parse preference arguments
        must_avoid = []
        must_have = []
        preferred_brand = None
        preferred_size = None

        for pref in preferences:
            if ':' not in pref:
                continue

            key, value = pref.split(':', 1)
            key = key.lower()

            # Remove quotes from value if present
            value = value.strip('"').strip("'")

            if key == 'avoid':
                must_avoid = [v.strip() for v in value.split(',')]
            elif key in ['must', 'require', 'needs']:
                must_have = [v.strip() for v in value.split(',')]
            elif key == 'brand':
                preferred_brand = value
            elif key == 'size':
                preferred_size = value

        # Build notes from preferences
        notes_parts = []
        if preferred_brand:
            notes_parts.append(f"Preferred brand: {preferred_brand}")
        if preferred_size:
            notes_parts.append(f"Preferred size: {preferred_size}")
        if must_have:
            notes_parts.append(f"Must have: {', '.join(must_have)}")

        notes = ". ".join(notes_parts) if notes_parts else None

        # Set preferences using intelligence service
        intelligence = ShoppingIntelligence(self.memory)
        intelligence.set_product_preference(
            product_name=product_name,
            notes=notes,
            must_avoid=must_avoid if must_avoid else None
        )

        # Build confirmation message
        confirmation = f"✅ **Preferences set for: {product_name}**\n\n"

        if preferred_brand:
            confirmation += f"• Preferred brand: **{preferred_brand}**\n"
        if preferred_size:
            confirmation += f"• Preferred size: **{preferred_size}**\n"
        if must_avoid:
            confirmation += f"• Must avoid: **{', '.join(must_avoid)}**\n"
        if must_have:
            confirmation += f"• Must have: **{', '.join(must_have)}**\n"

        confirmation += "\n_I'll warn you if you try to select products that don't match these preferences!_"

        logger.info(f"Set preferences for {product_name}: brand={preferred_brand}, avoid={must_avoid}")
        await update.message.reply_text(confirmation, parse_mode='Markdown')

    async def handle_budget(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /budget command - show spending insights and statistics.
        """
        from src.services.shopping_intelligence import ShoppingIntelligence

        intelligence = ShoppingIntelligence(self.memory)

        # Calculate spending statistics
        stats = intelligence.calculate_actual_typical_spending(weeks=8)

        if stats['sample_size'] == 0:
            await update.message.reply_text(
                "📊 **Budget Insights**\n\n"
                "No order history yet. Complete a few shops to see spending insights!",
                parse_mode='Markdown'
            )
            return

        # Build budget insights message
        message = "📊 **Your Spending Insights**\n\n"

        # Typical spending
        message += f"**Typical Weekly Spend:** £{stats['typical_weekly']:.2f}\n"
        message += f"  • Lowest: £{stats['min_weekly']:.2f}\n"
        message += f"  • Highest: £{stats['max_weekly']:.2f}\n"
        message += f"  • Based on: {stats['sample_size']} weeks\n"
        message += f"  • Confidence: {stats['confidence'].title()}\n\n"

        # Recent trend
        if len(stats['recent_weeks']) >= 2:
            recent_trend = stats['recent_weeks'][-2:]
            if recent_trend[-1] > recent_trend[-2]:
                trend = "📈 Increasing"
            elif recent_trend[-1] < recent_trend[-2]:
                trend = "📉 Decreasing"
            else:
                trend = "➡️ Stable"
            message += f"**Recent Trend:** {trend}\n\n"

        # Weekly breakdown
        if len(stats['recent_weeks']) > 0:
            message += "**Recent Weeks:**\n"
            for i, week_total in enumerate(reversed(stats['recent_weeks'][:4]), 1):
                weeks_ago = "" if i == 1 else f" ({i-1}w ago)"
                bar_length = int((week_total / stats['max_weekly']) * 10)
                bar = "▓" * bar_length + "░" * (10 - bar_length)
                message += f"  {bar} £{week_total:.2f}{weeks_ago}\n"

        message += "\n_Use /shop to start your next grocery order_"

        await update.message.reply_text(message, parse_mode='Markdown')

    async def handle_addstaples(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /addstaples command - show staples that need reordering with quick-add options.
        """
        from src.services.shopping_intelligence import ShoppingIntelligence

        intelligence = ShoppingIntelligence(self.memory)

        # Get all staples with their status
        staples = intelligence.check_staples_due_for_reorder(buffer_days=3)

        if not staples:
            await update.message.reply_text(
                "📦 **Staples Status**\n\n"
                "No staples configured yet. Use /status to see current configuration.",
                parse_mode='Markdown'
            )
            return

        # Build staples message with status indicators
        message = "📦 **Staples Reorder Status**\n\n"

        # Group by status
        due_items = [s for s in staples if s['status'] == 'due']
        soon_items = [s for s in staples if s['status'] == 'soon']
        ok_items = [s for s in staples if s['status'] == 'ok']
        new_items = [s for s in staples if s['status'] == 'new']

        # Show due items first
        if due_items:
            message += "**🔴 Due for Reorder:**\n"
            for item in due_items:
                weeks = item['last_ordered_days'] // 7 if item['last_ordered_days'] else 0
                message += f"  • {item['name']} ({weeks} weeks ago)\n"
            message += "\n"

        # Show soon items
        if soon_items:
            message += "**🟡 Reorder Soon:**\n"
            for item in soon_items:
                days = item['last_ordered_days']
                message += f"  • {item['name']} ({days} days ago)\n"
            message += "\n"

        # Show new items (never ordered)
        if new_items:
            message += "**🆕 Never Ordered:**\n"
            for item in new_items:
                message += f"  • {item['name']}\n"
            message += "\n"

        # Show ok items (stocked)
        if ok_items:
            message += "**✅ Well Stocked:**\n"
            for item in ok_items[:5]:  # Show first 5
                days = item['last_ordered_days']
                message += f"  • {item['name']} ({days} days ago)\n"
            if len(ok_items) > 5:
                message += f"  _...and {len(ok_items) - 5} more_\n"
            message += "\n"

        # Add suggestions
        suggestions = [s['name'] for s in due_items + soon_items]
        if suggestions:
            message += f"**💡 Suggested items to add:** {len(suggestions)}\n"
            message += "_Use /shop and add these items to your list_\n\n"
            message += "Suggested: " + ", ".join(suggestions[:5])
            if len(suggestions) > 5:
                message += f", +{len(suggestions) - 5} more"
        else:
            message += "✅ All staples are well stocked!"

        await update.message.reply_text(message, parse_mode='Markdown')

    async def handle_managestaples(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /managestaples command - review and confirm suggested staples.
        """
        from src.services.shopping_intelligence import ShoppingIntelligence

        intelligence = ShoppingIntelligence(self.memory)

        # Get current staples
        current_staples = self.memory.get_staples()

        # Get suggestions
        suggestions = intelligence.get_new_staple_suggestions()

        message = "📦 **Manage Staples**\n\n"

        # Show current staples
        if current_staples:
            message += "**✅ Current Staples:**\n"
            for staple in current_staples:
                message += f"  • {staple.name} (every {staple.reorder_after_weeks}w)\n"
            message += "\n"
        else:
            message += "**✅ Current Staples:** None configured yet\n\n"

        # Show suggestions
        if suggestions:
            high_conf = [s for s in suggestions if s['confidence'] == 'high']
            med_conf = [s for s in suggestions if s['confidence'] == 'medium']

            if high_conf:
                message += "**💡 Suggested Staples (High Confidence):**\n"
                for s in high_conf[:5]:  # Show first 5
                    weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
                    message += f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)\n"
                message += "\n"

            if med_conf:
                message += "**💡 Suggested Staples (Medium Confidence):**\n"
                for s in med_conf[:3]:  # Show first 3
                    weeks_text = f"every {s['frequency_weeks']}w" if s['frequency_weeks'] > 1 else "weekly"
                    message += f"  • {s['normalized_name'].title()} ({weeks_text}, bought {s['purchase_count']}x)\n"
                message += "\n"

            message += "_Tap buttons below to confirm suggestions_"

            # Create inline keyboard for top suggestions
            keyboard = []
            for s in (high_conf + med_conf)[:5]:  # Top 5 suggestions
                button_text = f"✅ Add {s['normalized_name'].title()} ({s['frequency_weeks']}w)"
                callback_data = f"staple_add_{s['normalized_name']}_{s['frequency_weeks']}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])

            # Add "done" button
            keyboard.append([InlineKeyboardButton("✔️ Done", callback_data="staple_done")])

            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(message, parse_mode='Markdown', reply_markup=reply_markup)

        else:
            message += "**💡 No new suggestions** - not enough purchase history yet.\n\n"
            message += "_Buy items regularly for 3+ weeks to get staple suggestions_"
            await update.message.reply_text(message, parse_mode='Markdown')

    async def handle_staple_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle callback queries from manage staples UI.
        """
        query = update.callback_query
        await query.answer()

        data = query.data

        if data == "staple_done":
            await query.edit_message_text("✅ **Staples updated!**\n\nUse /addstaples to see your current staples.")
            return

        if data.startswith("staple_add_"):
            # Parse callback data
            parts = data.replace("staple_add_", "").rsplit("_", 1)
            if len(parts) != 2:
                await query.edit_message_text("❌ Error parsing staple data")
                return

            product_name = parts[0].replace("_", " ")
            frequency_weeks = int(parts[1])

            # Add staple to configuration
            household = self.memory.get_household_config()

            if 'staples' not in household:
                household['staples'] = {'always_have': []}

            # Check if already exists
            existing_names = [s.get('name', '').lower() for s in household['staples'].get('always_have', [])]
            if product_name.lower() in existing_names:
                await query.edit_message_text(f"ℹ️ **{product_name.title()}** is already a staple!")
                return

            # Add new staple
            new_staple = Staple(
                name=product_name.title(),
                reorder_after_weeks=frequency_weeks
            )

            household['staples']['always_have'].append(new_staple.model_dump())
            self.memory.save_household_config(household)

            logger.info(f"Added staple: {product_name} (every {frequency_weeks}w)")

            # Update message
            await query.edit_message_text(
                f"✅ **Added {product_name.title()} as a staple!**\n\n"
                f"Reorder frequency: every {frequency_weeks} week{'s' if frequency_weeks > 1 else ''}\n\n"
                f"Use /managestaples to add more, or /addstaples to see status."
            )

    async def handle_add_staples(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle ADD_STAPLES intent - automatically add due staples to a new shopping session.
        """
        from src.services.shopping_intelligence import ShoppingIntelligence
        from src.bot.shopping_handler import ShoppingHandler

        intelligence = ShoppingIntelligence(self.memory)

        # Check which staples are due for reorder
        staples = intelligence.check_staples_due_for_reorder(buffer_days=3)
        due_staples = [s for s in staples if s['status'] in ['due', 'soon', 'new']]

        if not due_staples:
            # No staples due
            message = """📦 **Great news!** All your staples are stocked up.

Use `/shop` to start a regular shopping session, or check back later!"""
            await update.message.reply_text(message, parse_mode='Markdown')
            return

        # Get staple names
        staple_names = [s['name'] for s in due_staples]

        logger.info(f"Auto-adding {len(due_staples)} staples for shopping")

        # Start shopping with pre-populated staples
        shopping_handler = ShoppingHandler()
        await shopping_handler.start_shopping(update, context, initial_items=staple_names)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages using conversational orchestrator."""
        user = update.effective_user
        chat_id = update.effective_chat.id
        message_text = update.message.text

        logger.info(f"Message from {user.username}: {message_text}")

        # Skip if it's a command (already handled by specific handlers)
        if message_text.strip().startswith('/'):
            return

        # Build user context for tools
        user_context = {
            "shopping_handler": self.shopping_handler,
            "update": update,
            "context": context
        }

        # Process message with orchestrator
        result = await self.orchestrator.process_message(
            chat_id=chat_id,
            message=message_text,
            user_context=user_context
        )

        # Handle response
        if result["response"]:
            await update.message.reply_text(result["response"], parse_mode='Markdown')

        # Handle special UI needs
        if result["needs_ui"]:
            if result["ui_type"] == "product_selection":
                # Start product selection flow
                chat_id = update.effective_chat.id

                if chat_id in self.shopping_handler.user_sessions:
                    # Directly call done_collecting with the real update
                    # It will process the session items and show product selection
                    await self.shopping_handler.done_collecting(update, context)

    def _identify_user(self, telegram_id: int, username: str) -> str:
        """
        Identify which user (Household Member A or Household Member B) is sending the message.

        For now, returns None. In future, will match Telegram ID to user profiles.
        """
        # Check if Telegram ID is already linked
        users = self.memory.get_all_users()

        for user_id, user in users.items():
            if user.telegram_id == telegram_id:
                return user_id

        # Not linked yet
        logger.info(f"User {telegram_id} ({username}) not yet linked to a profile")
        return None
