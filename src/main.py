"""
Main entry point for the Grocery Shopper Agent.
"""

import logging
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters
)
from src.utils.config import config
from src.utils.logging_config import setup_logging
from src.bot.telegram_bot import GroceryBot
from src.bot.shopping_handler import ShoppingHandler, COLLECTING_ITEMS, SELECTING_PRODUCTS, CONFIRMING_ITEMS, REVIEWING_CART, FEEDBACK, CONFIRMING_PREFERENCE

logger = logging.getLogger(__name__)


def main():
    """Main function to start the bot."""
    # Setup logging
    setup_logging(log_level=config.log_level)

    logger.info("=== Starting Grocery Shopper Agent ===")
    logger.info(f"Environment: {config.environment}")
    logger.info(f"CLAUDE dir: {config.claude_dir}")

    # Initialize bot
    bot = GroceryBot(claude_dir=config.claude_dir)
    # Use the same shopping_handler instance for both ConversationHandler and orchestrator
    shopping_handler = bot.shopping_handler

    # Create Telegram application
    application = Application.builder().token(config.telegram_token).build()

    # Add shopping conversation handler
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("shop", shopping_handler.start_shopping)],
        states={
            COLLECTING_ITEMS: [
                CommandHandler("done", shopping_handler.done_collecting),
                CommandHandler("cancel", shopping_handler.cancel_shopping),
                MessageHandler(filters.TEXT & ~filters.COMMAND, shopping_handler.collect_item),
            ],
            SELECTING_PRODUCTS: [
                CallbackQueryHandler(shopping_handler.handle_product_selection, pattern="^(select_|skip_|show_options_)"),
            ],
            CONFIRMING_PREFERENCE: [
                CallbackQueryHandler(shopping_handler.handle_preference_confirmation, pattern="^pref_confirm_"),
            ],
            CONFIRMING_ITEMS: [
                CallbackQueryHandler(shopping_handler.confirm_add_to_cart, pattern="^confirm_add$"),
                CallbackQueryHandler(shopping_handler.cancel_shopping, pattern="^cancel_shopping$"),
            ],
            REVIEWING_CART: [
                CallbackQueryHandler(shopping_handler.view_full_cart, pattern="^view_cart$"),
                CallbackQueryHandler(shopping_handler.start_feedback, pattern="^start_feedback$"),
                CallbackQueryHandler(shopping_handler.done_shopping, pattern="^done_shopping$"),
            ],
            FEEDBACK: [
                CallbackQueryHandler(shopping_handler.handle_feedback, pattern="^feedback_"),
            ],
        },
        fallbacks=[CommandHandler("cancel", shopping_handler.cancel_shopping)],
        per_message=False,
    )

    application.add_handler(conv_handler)

    # Add basic command handlers
    application.add_handler(CommandHandler("start", bot.handle_start))
    application.add_handler(CommandHandler("help", bot.handle_help))
    application.add_handler(CommandHandler("status", bot.handle_status))
    application.add_handler(CommandHandler("setpref", bot.handle_setpref))
    application.add_handler(CommandHandler("budget", bot.handle_budget))
    application.add_handler(CommandHandler("addstaples", bot.handle_addstaples))
    application.add_handler(CommandHandler("managestaples", bot.handle_managestaples))

    # Add callback query handler for staple management
    application.add_handler(CallbackQueryHandler(bot.handle_staple_callback, pattern="^staple_"))

    # Add fallback callback handlers for orchestrator-initiated shopping flow
    # These handle callbacks when ConversationHandler isn't active
    application.add_handler(CallbackQueryHandler(
        shopping_handler.handle_product_selection,
        pattern="^(select_|skip_|show_options_)"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.handle_preference_confirmation,
        pattern="^pref_confirm_"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.confirm_add_to_cart,
        pattern="^confirm_add$"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.cancel_shopping,
        pattern="^cancel_shopping$"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.view_full_cart,
        pattern="^view_cart$"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.start_feedback,
        pattern="^start_feedback$"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.done_shopping,
        pattern="^done_shopping$"
    ))
    application.add_handler(CallbackQueryHandler(
        shopping_handler.handle_feedback,
        pattern="^feedback_"
    ))

    # Add message handler for regular text (lower priority)
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message)
    )

    # Start the bot
    logger.info("Bot starting - polling for messages...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
