"""
Shopping conversation handler for Telegram bot.
Manages the flow: collect items → search → show options → add to cart → confirm.
"""

import logging
import asyncio
import io
import base64
from typing import Dict, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import ContextTypes, ConversationHandler

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
from src.memory.claude_md_manager import ClaudeMDManager
from src.services.shopping_intelligence import ShoppingIntelligence

logger = logging.getLogger(__name__)

# Conversation states
COLLECTING_ITEMS, SELECTING_PRODUCTS, CONFIRMING_ITEMS, REVIEWING_CART, CONFIRMING_ORDER, FEEDBACK, CONFIRMING_PREFERENCE = range(7)


def _search_products_sync(items: List[str]) -> Dict[str, List[Dict]]:
    """
    Search for products synchronously (runs in thread).

    Args:
        items: List of item names to search for

    Returns:
        Dictionary mapping item names to product results
    """
    products_found = {}

    with PlaywrightManager(headless=True) as pm:
        if not pm.has_session("ocado"):
            raise RuntimeError("Ocado session not found")

        browser, ocado_context, page = pm.create_context(store_name="ocado")
        ocado = OcadoStore(pm)

        for item in items:
            products = ocado.search_product(page, item, max_results=4)
            if products:
                products_found[item] = products

    return products_found


def _download_images_batch_sync(image_urls: List[str]) -> Dict[str, bytes]:
    """
    Download multiple images using authenticated browser session.

    Args:
        image_urls: List of image URLs to download

    Returns:
        Dictionary mapping URL to image bytes
    """
    results = {}

    if not image_urls:
        return results

    try:
        with PlaywrightManager(headless=True) as pm:
            browser, context, page = pm.create_context(store_name="ocado")

            for url in image_urls:
                try:
                    # Navigate to image URL to download it with session cookies
                    response = page.goto(url, wait_until="domcontentloaded", timeout=8000)

                    if response and response.status == 200:
                        image_bytes = response.body()
                        results[url] = image_bytes
                        logger.info(f"Downloaded image: {len(image_bytes)} bytes from {url[-20:]}")
                    else:
                        logger.warning(f"Failed to download image: {response.status if response else 'No response'}")

                except Exception as e:
                    logger.warning(f"Error downloading image {url[-20:]}: {e}")
                    continue

    except Exception as e:
        logger.error(f"Error in batch image download: {e}")

    return results


def _add_to_cart_sync(products_found: Dict[str, List[Dict]]) -> tuple:
    """
    Add products to cart synchronously (runs in thread).

    Args:
        products_found: Dictionary mapping item names to product lists

    Returns:
        Tuple of (added_items, failed_items, cart_summary)
    """
    added_items = []
    failed_items = []
    cart_summary = None

    with PlaywrightManager(headless=True) as pm:
        browser, ocado_context, page = pm.create_context(store_name="ocado")
        ocado = OcadoStore(pm)

        for item_name, products in products_found.items():
            # Navigate to home page to clear any previous search state
            logger.info(f"Resetting page state for: {item_name}")
            page.goto(ocado.base_url, wait_until="domcontentloaded")
            pm.human_delay(1000, 2000)

            success = ocado.add_to_cart(page, item_name, quantity=1, products=products)
            if success:
                added_items.append(item_name)
            else:
                failed_items.append(item_name)

        # View cart to get summary
        cart_summary = ocado.view_cart(page)

    return added_items, failed_items, cart_summary


class ShoppingHandler:
    """Handles the shopping conversation flow."""

    # Sessions expire after 2 hours of inactivity
    SESSION_TTL_SECONDS = 2 * 60 * 60

    def __init__(self):
        self.user_sessions: Dict[int, Dict] = {}  # Store shopping sessions by user_id
        self.memory = ClaudeMDManager()
        self.intelligence = ShoppingIntelligence(self.memory)

    def _cleanup_expired_sessions(self):
        """Remove sessions older than SESSION_TTL_SECONDS."""
        import time
        current_time = time.time()
        expired = [
            chat_id for chat_id, session in self.user_sessions.items()
            if current_time - session.get('last_activity', 0) > self.SESSION_TTL_SECONDS
        ]
        for chat_id in expired:
            # Cancel any pending tasks
            for task in self.user_sessions[chat_id].get('pending_tasks', []):
                if not task.done():
                    task.cancel()
            del self.user_sessions[chat_id]
            logger.info(f"Cleaned up expired session for chat {chat_id}")

    def _touch_session(self, chat_id: int):
        """Update last activity timestamp for a session."""
        import time
        if chat_id in self.user_sessions:
            self.user_sessions[chat_id]['last_activity'] = time.time()

    async def start_shopping(self, update: Update, context: ContextTypes.DEFAULT_TYPE, initial_items: List[str] = None) -> int:
        """
        Start the shopping conversation.

        Args:
            update: Telegram update
            context: Telegram context
            initial_items: Optional list of items to pre-populate (e.g., due staples)

        Returns:
            Conversation state
        """
        user = update.effective_user
        chat_id = update.effective_chat.id

        logger.info(f"Starting shopping for user {user.id} in chat {chat_id}")

        # Clean up old sessions before creating new one
        self._cleanup_expired_sessions()

        # Initialize shopping session
        import time
        self.user_sessions[chat_id] = {
            'items': initial_items[:] if initial_items else [],  # Copy list if provided
            'products_found': {},
            'image_cache': {},
            'cart_summary': None,
            'pending_tasks': [],  # Track background search tasks
            'last_activity': time.time()
        }

        # Check for staples that need reordering (proactive reminder)
        staples = self.intelligence.check_staples_due_for_reorder(buffer_days=3)
        due_staples = [s for s in staples if s['status'] in ['due', 'soon']]

        # Build message based on whether items were pre-populated
        if initial_items:
            # Items already added (from ADD_STAPLES intent)
            message = f"🛒 **Shopping Started with {len(initial_items)} items!**\n\n"
            message += "**Added to your list:**\n"
            for item in initial_items[:10]:  # Show first 10
                message += f"  • {item}\n"
            if len(initial_items) > 10:
                message += f"  _...and {len(initial_items) - 10} more_\n"
            message += "\n"
            message += "**What's next?**\n"
            message += "• Send more items to add (one per message, or comma-separated)\n"
            message += "• Send /done when ready to search and select\n"
            message += "• Send /cancel to cancel\n"

            # Start background search for pre-populated items
            session = self.user_sessions[chat_id]
            task = asyncio.create_task(self._search_and_cache_items(session, initial_items))
            session['pending_tasks'].append(task)
            logger.info(f"Started background search for {len(initial_items)} pre-populated items")

        else:
            # Regular start - no items yet
            message = """🛒 **Let's go shopping on Ocado!**

Send me the items you want to buy.
You can send one item per message, or multiple items separated by commas.

Examples:
• oat milk
• eggs, sourdough bread, cherry tomatoes
• semi-skimmed milk

When you're done, send /done to review and add to cart.
Send /cancel to stop shopping.
"""

            # Add proactive reminder for due staples (only if not already added)
            if due_staples:
                reminder = "\n\n💡 **Reminder:** These staples are due for reorder:\n"
                for staple in due_staples[:5]:  # Show first 5
                    if staple['status'] == 'due':
                        reminder += f"  🔴 {staple['name']}"
                    else:
                        reminder += f"  🟡 {staple['name']}"

                    if staple['last_ordered_days']:
                        weeks = staple['last_ordered_days'] // 7
                        reminder += f" ({weeks}w ago)\n"
                    else:
                        reminder += " (never ordered)\n"

                if len(due_staples) > 5:
                    reminder += f"  _...and {len(due_staples) - 5} more_\n"

                reminder += "\n_Say \"add my staples\" to include them all_"
                message += reminder

        await update.message.reply_text(message, parse_mode='Markdown')
        return COLLECTING_ITEMS

    async def _search_and_cache_items(self, session: dict, items: List[str]):
        """
        Background task: Search for items and cache images.
        Updates session['products_found'] and session['image_cache'] as results come in.
        """
        try:
            logger.info(f"Background search starting for {len(items)} items")

            # Search for products
            products_found = await asyncio.to_thread(_search_products_sync, items)
            session['products_found'].update(products_found)

            # Collect all image URLs
            all_image_urls = []
            for products in products_found.values():
                for product in products:
                    img_url = product.get('image_url')
                    if img_url and img_url not in session['image_cache']:
                        all_image_urls.append(img_url)

            # Download images if any
            if all_image_urls:
                logger.info(f"Background image download starting for {len(all_image_urls)} images")
                image_cache = await asyncio.to_thread(_download_images_batch_sync, all_image_urls)
                session['image_cache'].update(image_cache)
                logger.info(f"Background caching complete: {len(image_cache)} images cached")

        except Exception as e:
            logger.error(f"Error in background search and cache: {e}")

    async def collect_item(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Collect items from user messages. Supports comma-separated lists."""
        chat_id = update.effective_chat.id
        message_text = update.message.text.strip()

        if chat_id not in self.user_sessions:
            await update.message.reply_text("Session expired. Use /shop to start again.")
            return ConversationHandler.END

        self._touch_session(chat_id)
        session = self.user_sessions[chat_id]

        # Parse comma-separated items
        raw_items = [item.strip() for item in message_text.split(',')]
        # Filter out empty strings
        new_items = [item for item in raw_items if item]

        if not new_items:
            await update.message.reply_text("Please send at least one item name.")
            return COLLECTING_ITEMS

        # Add all items to list
        session['items'].extend(new_items)

        # Send confirmation
        if len(new_items) == 1:
            confirmation = f"✓ Added: **{new_items[0]}**"
        else:
            items_list = '\n'.join(f"  • {item}" for item in new_items)
            confirmation = f"✓ Added {len(new_items)} items:\n{items_list}"

        total_count = len(session['items'])
        await update.message.reply_text(
            f"{confirmation}\n\n"
            f"Total items: {total_count}\n\n"
            f"Send more items, or /done when finished.",
            parse_mode='Markdown'
        )

        # Start background search and image caching (track task for later)
        task = asyncio.create_task(self._search_and_cache_items(session, new_items))
        session['pending_tasks'].append(task)
        logger.info(f"Started background search for: {', '.join(new_items)}")

        return COLLECTING_ITEMS

    async def done_collecting(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """User finished collecting items. Use cached results if available."""
        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await update.message.reply_text("Session expired. Use /shop to start again.")
            return ConversationHandler.END

        self._touch_session(chat_id)
        session = self.user_sessions[chat_id]
        items = session['items']

        if not items:
            await update.message.reply_text("No items added yet! Send an item name or /cancel to stop.")
            return COLLECTING_ITEMS

        # Wait for any pending background tasks to complete
        pending_tasks = session.get('pending_tasks', [])
        if pending_tasks:
            # Check if any tasks are still running
            still_running = [t for t in pending_tasks if not t.done()]
            if still_running:
                await update.message.reply_text(
                    f"⏳ Finishing up background searches...",
                    parse_mode='Markdown'
                )
                logger.info(f"Waiting for {len(still_running)} background tasks to complete")

            # Wait for all tasks (including already-done ones for safety)
            await asyncio.gather(*pending_tasks, return_exceptions=True)
            session['pending_tasks'] = []  # Clear completed tasks
            logger.info("All background tasks completed")

        # Check which items need searching (not in cache)
        products_found = session.get('products_found', {})
        items_to_search = [item for item in items if item not in products_found]

        # Search for any missing items
        if items_to_search:
            await update.message.reply_text(
                f"🔍 Searching for {len(items_to_search)} items...",
                parse_mode='Markdown'
            )

            try:
                new_products = await asyncio.to_thread(_search_products_sync, items_to_search)
                products_found.update(new_products)
                session['products_found'] = products_found
            except RuntimeError as e:
                await update.message.reply_text(
                    f"❌ {str(e)}. Please run setup_auth.py first."
                )
                return ConversationHandler.END
            except Exception as e:
                logger.error(f"Error searching products: {e}")
                await update.message.reply_text(
                    f"❌ Error searching Ocado: {str(e)}"
                )
                return ConversationHandler.END
        else:
            # Everything already cached!
            await update.message.reply_text(
                f"✨ All {len(items)} items ready instantly!",
                parse_mode='Markdown'
            )

        # Check if any items were found
        found_items = {item: products for item, products in products_found.items() if products}
        not_found = [item for item in items if item not in products_found or not products_found[item]]

        if not found_items:
            await update.message.reply_text(
                f"❌ Couldn't find any of those items on Ocado. Try different search terms?"
            )
            return ConversationHandler.END

        if not_found:
            not_found_msg = "⚠️ Couldn't find:\n"
            for item in not_found:
                not_found_msg += f"• {item}\n"
            await update.message.reply_text(not_found_msg)

        # Rank products by learned preference (staples first, then approved, then trial, then unknown)
        for item_name, products in found_items.items():
            ranked_products = self._rank_products_by_preference(products)
            found_items[item_name] = ranked_products
            # IMPORTANT: Update session with ranked products so they display in correct order
            session['products_found'][item_name] = ranked_products

        # Initialize selection tracking
        session['selected_products'] = {}
        session['items_to_select'] = list(found_items.keys())
        session['current_selection_index'] = 0

        # Collect image URLs that aren't already cached
        image_cache = session.get('image_cache', {})
        missing_image_urls = []
        for item_name, products in found_items.items():
            for product in products[:4]:  # Max 4 per item
                image_url = product.get('image_url')
                if image_url and image_url not in image_cache:
                    missing_image_urls.append(image_url)

        # Download missing images if needed
        if missing_image_urls:
            await update.message.reply_text(
                f"✅ Found {len(found_items)} items!\n\n"
                f"⏳ Downloading {len(missing_image_urls)} product images..."
            )

            # Download missing images - await instead of background task to ensure they're ready
            try:
                logger.info(f"Starting download of {len(missing_image_urls)} missing images")
                new_images = await asyncio.to_thread(_download_images_batch_sync, missing_image_urls)
                image_cache.update(new_images)
                session['image_cache'] = image_cache
                logger.info(f"Downloaded {len(new_images)}/{len(missing_image_urls)} images")
            except Exception as e:
                logger.error(f"Error downloading images: {e}")
        else:
            # All images already cached!
            await update.message.reply_text(
                f"✅ Found {len(found_items)} items with all images ready!"
            )

        return await self._show_product_options(update, session)

    def _find_matching_product(self, search_product_name: str):
        """
        Find a matching product in memory using fuzzy matching.

        Args:
            search_product_name: Product name from search results

        Returns:
            Product from memory if found, None otherwise
        """
        # Try exact match first
        exact = self.memory.get_product(search_product_name)
        if exact:
            return exact

        # Fuzzy matching: normalize and compare
        all_products = self.memory.get_all_products()
        search_normalized = search_product_name.lower().strip()

        # Remove common variations for comparison
        def normalize_for_comparison(name):
            n = name.lower().strip()
            # Remove extra spaces
            n = ' '.join(n.split())
            return n

        search_norm = normalize_for_comparison(search_product_name)

        best_match = None
        best_score = 0

        for product_name, product in all_products.items():
            product_norm = normalize_for_comparison(product_name)

            # Calculate similarity score
            score = 0

            # Exact match after normalization
            if search_norm == product_norm:
                return product

            # Check if one contains the other (high confidence)
            if search_norm in product_norm or product_norm in search_norm:
                score = 90

            # Check word overlap with multiple scoring methods
            search_words = set(search_norm.split())
            product_words = set(product_norm.split())
            common_words = search_words & product_words

            # Extract first word as potential brand indicator
            search_first_word = search_norm.split()[0] if search_norm else ""
            product_first_word = product_norm.split()[0] if product_norm else ""

            # Brand mismatch penalty: if first words differ significantly, penalize
            brand_penalty = 0
            if search_first_word and product_first_word:
                if search_first_word != product_first_word:
                    # Check if it's a known brand vs brand mismatch
                    known_brands = ['m&s', 'ocado', 'picard', 'finnebrogue', 'yeo', 'plenish',
                                   'alpro', 'gail', 'natoora', 'meridian', 'lindt', 'boursin']
                    if any(brand in search_first_word for brand in known_brands) or \
                       any(brand in product_first_word for brand in known_brands):
                        # Different brands - strong penalty
                        brand_penalty = 30

            if len(search_words) > 0 and len(product_words) > 0:
                # Method 1: Jaccard similarity (intersection / union)
                union_words = search_words | product_words
                jaccard = len(common_words) / len(union_words)
                score1 = jaccard * 100

                # Method 2: Percentage of search words found in product
                search_coverage = len(common_words) / len(search_words)
                score2 = search_coverage * 90

                # Method 3: Percentage of product words found in search
                product_coverage = len(common_words) / len(product_words)
                score3 = product_coverage * 85

                # Use the best scoring method
                score = max(score, score1, score2, score3)

            # Apply brand penalty
            score = max(0, score - brand_penalty)

            # Threshold at 50 for better precision
            if score > best_score and score >= 50:
                best_score = score
                best_match = product

        if best_match:
            logger.info(f"Fuzzy matched '{search_product_name}' -> '{best_match.name}' (score: {best_score:.1f})")

        return best_match

    def _rank_products_by_preference(self, products: List[Dict]) -> List[Dict]:
        """
        Rank products by learned preference.
        Priority: staple > approved > trial > unknown

        Args:
            products: List of product dictionaries

        Returns:
            Sorted list with preferred items first
        """
        # Define priority order
        status_priority = {
            'staple': 0,
            'approved': 1,
            'trial': 2,
            'unknown': 3
        }

        def get_sort_key(product):
            # Check if we've learned about this product using fuzzy matching
            learned = self._find_matching_product(product['name'])
            if learned:
                priority = status_priority.get(learned.status, 3)
                # Use purchase count as secondary sort (more purchases = higher priority)
                return (priority, -learned.purchase_count)
            else:
                # Unknown product - lowest priority
                return (3, 0)

        # Sort products by preference
        sorted_products = sorted(products, key=get_sort_key)

        # Log the ranking
        logger.info("Ranked products by preference:")
        for i, p in enumerate(sorted_products[:4]):
            learned = self._find_matching_product(p['name'])
            status = learned.status if learned else 'unknown'
            logger.info(f"  {i+1}. {p['name'][:40]} ({status})")

        return sorted_products

    def _check_preference_violations(self, item_name: str, selected_product: Dict) -> List[str]:
        """
        Check if selected product violates any detailed preferences.

        Args:
            item_name: Generic item name (e.g., "ham")
            selected_product: The product dict user selected

        Returns:
            List of warning messages (empty if no violations)
        """
        warnings = []

        # Find products in memory that match this item category and have preferences
        all_products = self.memory.get_all_products()
        preference_products = []

        for product in all_products.values():
            # Check if this product matches the item category
            # (e.g., "ham" should match "Finnebrogue Better Naked Ham")
            if item_name.lower() in product.name.lower():
                if product.detailed_preferences:
                    preference_products.append(product)

        if not preference_products:
            # No preferences set for this item type
            return warnings

        # Use the first matching product's preferences (could enhance to merge multiple)
        reference_product = preference_products[0]
        prefs = reference_product.detailed_preferences
        selected_name = selected_product['name'].lower()

        logger.info(f"Checking preferences for {item_name}: {selected_product['name']}")
        logger.info(f"Reference product: {reference_product.name}")

        # Check must-avoid ingredients
        if prefs.must_avoid:
            for avoid in prefs.must_avoid:
                # Check if the avoid term appears in product name
                # Note: This is a heuristic - actual ingredient lists would be better
                if avoid.lower() in selected_name:
                    warnings.append(f"⚠️ May contain **{avoid}** - you usually avoid this")
                    logger.info(f"Violation: contains {avoid}")
                # Also check if it's NOT the preferred brand (indirect check)
                elif reference_product.brand and reference_product.brand.lower() not in selected_name:
                    # Different brand than usual - might have the avoided ingredient
                    warnings.append(f"⚠️ Different brand than usual ({reference_product.brand}) - may not avoid **{avoid}**")
                    logger.info(f"Violation: different brand, might contain {avoid}")

        # Check preferred brand
        if prefs.preferred_brand:
            if prefs.preferred_brand.lower() not in selected_name:
                # Check if it's in acceptable alternatives
                is_acceptable = False
                if prefs.acceptable_brands:
                    is_acceptable = any(brand.lower() in selected_name for brand in prefs.acceptable_brands)

                if not is_acceptable:
                    warnings.append(f"ℹ️ You usually get **{prefs.preferred_brand}**")
                    logger.info(f"Different brand: usual={prefs.preferred_brand}")

        # Check must-have requirements
        if prefs.must_have:
            missing = []
            for requirement in prefs.must_have:
                if requirement.lower() not in selected_name:
                    missing.append(requirement)

            if missing:
                warnings.append(f"ℹ️ May be missing: **{', '.join(missing)}**")
                logger.info(f"Missing requirements: {missing}")

        # Check preferred size
        if prefs.preferred_size and prefs.preferred_size.lower() not in selected_name:
            warnings.append(f"ℹ️ Different size - you usually get **{prefs.preferred_size}**")
            logger.info(f"Different size: usual={prefs.preferred_size}")

        # Add reference to what the user usually buys
        if warnings and reference_product.status == 'staple':
            warnings.append(f"\n_Your usual: {reference_product.name}_")

        return warnings

    async def _show_preference_warning(self, update, session) -> int:
        """
        Show preference violation warning and ask for confirmation.

        Args:
            update: Telegram update
            session: User session with 'pending_selection' containing warnings

        Returns:
            CONFIRMING_PREFERENCE state
        """
        pending = session['pending_selection']
        product = pending['product']
        warnings = pending['warnings']
        item_name = pending['item_name']

        # Build warning message
        message = f"**Preference Check for: {item_name}**\n\n"
        message += f"You selected:\n**{product['name']}**\n£{product['price']}\n\n"

        # Add warnings
        message += "**Heads up:**\n"
        for warning in warnings:
            message += f"{warning}\n"

        message += "\n**Do you want to add this anyway?**"

        # Create keyboard
        keyboard = [
            [InlineKeyboardButton("✅ Yes, add this", callback_data="pref_confirm_yes")],
            [InlineKeyboardButton("🔙 Choose different product", callback_data="pref_confirm_no")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Send warning message
        await update.effective_chat.send_message(
            text=message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return CONFIRMING_PREFERENCE

    async def _show_product_options(self, update, session) -> int:
        """Show product options for current item."""
        items_to_select = session['items_to_select']
        index = session['current_selection_index']

        # Check if we're done selecting
        if index >= len(items_to_select):
            return await self._show_selection_summary(update, session)

        item_name = items_to_select[index]
        products = session['products_found'][item_name]

        # Check if we should skip staple auto-select (user clicked "see other options")
        show_all = session.get('show_all_options', False)
        session['show_all_options'] = False  # Reset flag

        # Check if first product is a staple - offer auto-select (unless overridden)
        if products and not show_all:
            first_product = products[0]
            learned = self.memory.get_product(first_product['name'])

            if learned and learned.status == 'staple':
                # Auto-select staple with quick confirmation
                logger.info(f"Staple detected: {first_product['name']}")

                message = f"**{item_name}** ({index + 1} of {len(items_to_select)})\n\n"
                message += f"⭐ **Your usual:** {first_product['name'][:45]}\n"
                message += f"£{first_product['price']}\n\n"
                message += f"_You've bought this {learned.purchase_count} times_"

                keyboard = [
                    [InlineKeyboardButton(f"✅ Yes, add this (£{first_product['price']})", callback_data=f"select_{index}_0")],
                    [InlineKeyboardButton("🔍 See other options", callback_data=f"show_options_{index}")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)

                await update.effective_chat.send_message(
                    text=message,
                    parse_mode='Markdown',
                    reply_markup=reply_markup
                )

                return SELECTING_PRODUCTS

        # Delete previous message to keep chat clean
        if update.callback_query:
            try:
                await update.callback_query.message.delete()
            except:
                pass

        # Get cached images
        image_cache = session.get('image_cache', {})
        media_group = []

        # Build media group from cached images
        for i, product in enumerate(products[:4]):
            image_url = product.get('image_url')
            logger.info(f"Product {i+1}: {product['name'][:30]} - Image URL: {image_url}")

            if image_url and image_url in image_cache:
                # Use cached image
                image_bytes = image_cache[image_url]

                # Check if product has been purchased before (for learned indicators)
                learned_product = self.memory.get_product(product['name'])
                status_indicator = ""
                if learned_product:
                    if learned_product.status == 'staple':
                        status_indicator = " ⭐"
                    elif learned_product.status == 'approved':
                        status_indicator = " ✅"
                    elif learned_product.status == 'trial':
                        status_indicator = " 🔄"

                # Add caption
                if i == 0:
                    caption_text = f"**{item_name}** ({index + 1} of {len(items_to_select)})\n\n"
                    caption_text += f"Option {i+1}: {product['name'][:40]}{status_indicator}\n£{product['price']}"
                else:
                    caption_text = f"Option {i+1}: {product['name'][:40]}{status_indicator}\n£{product['price']}"

                # Create BytesIO object from cached image bytes
                # Use bytes directly instead of BytesIO to avoid file pointer issues
                media_group.append(InputMediaPhoto(
                    media=image_bytes,
                    caption=caption_text,
                    filename=f'product_{i}.jpg'
                ))

        # Send images as a media group if we have any
        if media_group:
            try:
                await update.effective_chat.send_media_group(media=media_group)
                logger.info(f"Sent media group with {len(media_group)} cached images")
            except Exception as e:
                logger.error(f"Failed to send media group: {e}")
                # Continue anyway to show selection buttons
        else:
            # No cached images yet - show message
            if any(p.get('image_url') for p in products[:4]):
                await update.effective_chat.send_message("⏳ Images still loading...")
            else:
                logger.warning(f"No image URLs found for {item_name}")

        # Build selection message
        message = f"**Select your option for: {item_name}**\n\n"

        # Check if any products have been learned
        has_learned = False
        for i, product in enumerate(products[:4]):
            # Check learned status
            learned_product = self.memory.get_product(product['name'])
            status_indicator = ""
            if learned_product:
                has_learned = True
                if learned_product.status == 'staple':
                    status_indicator = " ⭐"
                elif learned_product.status == 'approved':
                    status_indicator = " ✅"
                elif learned_product.status == 'trial':
                    status_indicator = " 🔄"

            # Shorten product name for display
            short_name = product['name'][:30]
            if len(product['name']) > 30:
                short_name += "..."
            message += f"{i+1}. {short_name}{status_indicator} - £{product['price']}\n"

        # Add legend if any learned products
        if has_learned:
            message += "\n_🔄 tried before • ✅ you like • ⭐ your usual_\n"

        message += "\nTap a button to select:"

        # Create keyboard with better labels
        keyboard = []
        for i, product in enumerate(products[:4]):
            # Extract brand/key words from product name for button
            name_words = product['name'].split()[:3]  # First 3 words
            button_label = f"{i+1}. {' '.join(name_words)} (£{product['price']})"

            # Limit button text to 35 chars
            if len(button_label) > 35:
                button_label = button_label[:32] + "..."

            keyboard.append([InlineKeyboardButton(
                button_label,
                callback_data=f"select_{index}_{i}"
            )])

        keyboard.append([InlineKeyboardButton("⏭️ Skip this item", callback_data=f"skip_{index}")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        # Send selection message
        await update.effective_chat.send_message(
            text=message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return SELECTING_PRODUCTS

    async def handle_product_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle product selection from user."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired. Use /shop to start again.")
            return ConversationHandler.END

        self._touch_session(chat_id)
        session = self.user_sessions[chat_id]
        items_to_select = session['items_to_select']
        index = session['current_selection_index']

        # Parse callback data
        callback_data = query.data

        if callback_data.startswith('select_'):
            # User selected a product
            _, item_index, product_index = callback_data.split('_')
            item_index = int(item_index)
            product_index = int(product_index)

            item_name = items_to_select[item_index]
            selected_product = session['products_found'][item_name][product_index]

            # Check for preference violations BEFORE storing selection
            warnings = self._check_preference_violations(item_name, selected_product)

            if warnings:
                # Store pending selection for confirmation
                session['pending_selection'] = {
                    'item_name': item_name,
                    'item_index': item_index,
                    'product': selected_product,
                    'warnings': warnings
                }
                logger.info(f"Preference warnings for {selected_product['name']}: {len(warnings)} warnings")

                # Show warning and ask for confirmation
                try:
                    await query.message.delete()
                except:
                    pass

                return await self._show_preference_warning(update, session)

            # No violations - store selection and continue
            session['selected_products'][item_name] = selected_product
            logger.info(f"User selected: {selected_product['name']} for {item_name}")

        elif callback_data.startswith('show_options_'):
            # User wants to see all options instead of auto-selecting staple
            item_index = int(callback_data.split('_')[2])
            logger.info(f"Showing all options for index {item_index}")

            # Don't increment index - stay on same item and show full options
            # Delete the staple prompt message
            try:
                await query.message.delete()
            except:
                pass

            # Directly call the product display with all options (bypassing staple check)
            session['show_all_options'] = True  # Flag to skip staple check
            return await self._show_product_options(update, session)

        elif callback_data.startswith('skip_'):
            # User skipped this item
            item_index = int(callback_data.split('_')[1])
            item_name = items_to_select[item_index]
            logger.info(f"User skipped: {item_name}")

        # Move to next item
        session['current_selection_index'] = index + 1

        # Show next item or summary
        return await self._show_product_options(update, session)

    async def handle_preference_confirmation(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle user's response to preference warning."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired. Use /shop to start again.")
            return ConversationHandler.END

        session = self.user_sessions[chat_id]
        pending = session.get('pending_selection')

        if not pending:
            await query.edit_message_text("Error: No pending selection. Use /shop to start again.")
            return ConversationHandler.END

        callback_data = query.data

        # Delete the warning message
        try:
            await query.message.delete()
        except:
            pass

        if callback_data == 'pref_confirm_yes':
            # User confirmed - add the product despite warnings
            item_name = pending['item_name']
            product = pending['product']

            session['selected_products'][item_name] = product
            logger.info(f"User confirmed selection despite warnings: {product['name']}")

            # Clear pending selection
            session['pending_selection'] = None

            # Move to next item
            session['current_selection_index'] += 1

            # Show next item or summary
            return await self._show_product_options(update, session)

        elif callback_data == 'pref_confirm_no':
            # User wants to choose different product
            logger.info(f"User rejected selection, going back to options")

            # Clear pending selection
            session['pending_selection'] = None

            # Stay on same item - show options again
            return await self._show_product_options(update, session)

        return CONFIRMING_PREFERENCE

    async def _show_selection_summary(self, update, session) -> int:
        """Show summary of selected products with intelligence analysis."""
        selected_products = session['selected_products']

        if not selected_products:
            query = update.callback_query
            try:
                await query.message.delete()
            except:
                pass
            await update.effective_chat.send_message(
                "No items selected. Use /shop to start again."
            )
            return ConversationHandler.END

        # Delete previous selection message
        if update.callback_query:
            try:
                await update.callback_query.message.delete()
            except:
                pass

        # Prepare items for intelligence analysis
        analyzed_items = []
        for item_name, product in selected_products.items():
            analyzed_items.append({
                'name': product['name'],
                'price': product['price'],
                'quantity': 1
            })

        # Analyze with intelligence
        analysis = self.intelligence.analyze_shopping_list(analyzed_items)
        session['analysis'] = analysis

        # Build summary message
        message = "**✅ Your Selections:**\n\n"

        for item_name, product in selected_products.items():
            message += f"**{item_name}**\n"
            message += f"→ {product['name']}\n"
            message += f"→ £{product['price']}\n\n"

        # Add intelligence insights
        message += "\n**Smart Analysis:**\n\n"

        # Budget info
        budget_msg = analysis['budget_analysis']['message']
        message += f"{budget_msg}\n\n"

        # New items needing approval
        if analysis['needs_approval']:
            message += f"**🆕 New items ({len(analysis['needs_approval'])}):**\n"
            for item in analysis['needs_approval']:
                reason = item.get('approval_reason', '')
                message += f"• {item['name'][:40]} - £{item['price']}\n"
                if reason:
                    message += f"  _{reason}_\n"
            message += "\n"

        # Auto-approved items
        if analysis['auto_approved']:
            message += f"**✓ Auto-approved ({len(analysis['auto_approved'])} items)**\n"
            message += f"_Your usual staples and approved items_\n\n"

        message += "\n**Proceed with adding these to your Ocado cart?**"

        keyboard = [
            [
                InlineKeyboardButton("✅ Yes, add to cart", callback_data="confirm_add"),
                InlineKeyboardButton("❌ Cancel", callback_data="cancel_shopping")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Send summary as new message
        await update.effective_chat.send_message(
            text=message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return CONFIRMING_ITEMS

    async def confirm_add_to_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Add items to Ocado cart after confirmation."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired. Use /shop to start again.")
            return ConversationHandler.END

        session = self.user_sessions[chat_id]
        selected_products = session.get('selected_products', {})

        if not selected_products:
            await query.edit_message_text("No items selected.")
            return ConversationHandler.END

        # Convert selected products to format expected by _add_to_cart_sync
        # The function expects {item_name: [product_list]} but we have {item_name: single_product}
        # So wrap each product in a list
        products_for_cart = {name: [product] for name, product in selected_products.items()}

        # Add items to cart
        await query.edit_message_text("🛒 Adding items to your Ocado cart...")

        # Add items in separate thread
        try:
            added_items, failed_items, cart = await asyncio.to_thread(
                _add_to_cart_sync,
                products_for_cart
            )
            session['cart_summary'] = cart
        except Exception as e:
            logger.error(f"Error adding to cart: {e}")
            await query.edit_message_text(
                f"❌ Error adding items to cart: {str(e)}"
            )
            return ConversationHandler.END

        # Record order with intelligence service
        newly_approved = []  # Track products that just moved trial → approved
        if added_items and cart.get('items'):
            try:
                # Check purchase counts BEFORE recording order
                products_before = {}
                for item in cart.get('items', []):
                    product = self.memory.get_product(item['name'])
                    if product:
                        products_before[item['name']] = product.purchase_count

                # Record the order (this updates product states)
                order = self.intelligence.record_order(
                    order_data=cart,
                    store='ocado'
                )
                session['order'] = order
                logger.info(f"Recorded order in memory system")

                # Check which products just moved to approved (2nd purchase)
                for item in cart.get('items', []):
                    product_after = self.memory.get_product(item['name'])
                    if product_after and product_after.status == 'approved':
                        before_count = products_before.get(item['name'], 0)
                        if before_count == 1 and product_after.purchase_count == 2:
                            # Just moved from trial (1st) to approved (2nd)
                            newly_approved.append(item['name'])
                            logger.info(f"Product newly approved: {item['name']}")

            except Exception as e:
                logger.error(f"Error recording order: {e}")

        # Send summary
        summary_message = "**✅ Items Added to Cart**\n\n"

        if added_items:
            summary_message += "**Successfully added:**\n"
            for item in added_items:
                summary_message += f"• {item}\n"

        if failed_items:
            summary_message += f"\n**Failed to add:**\n"
            for item in failed_items:
                summary_message += f"• {item}\n"

        if cart['total']:
            summary_message += f"\n**Cart Total:** {cart['total']}\n"

        # Show intelligence insights
        analysis = session.get('analysis', {})
        budget_analysis = analysis.get('budget_analysis', {})
        if budget_analysis and budget_analysis.get('level') in ['confirm', 'review']:
            summary_message += f"\n{budget_analysis['message']}\n"

        # Show newly approved products (2nd purchase)
        if newly_approved:
            summary_message += "\n**✅ Building Your Preferences:**\n"
            for product_name in newly_approved:
                summary_message += f"• {product_name[:45]}\n"
            summary_message += "_You bought these before! I'll remember you like them._\n"

        summary_message += "\n**What's next?**"

        keyboard = [
            [InlineKeyboardButton("🛒 View Full Cart", callback_data="view_cart")],
            [InlineKeyboardButton("💬 Rate Items (help me learn)", callback_data="start_feedback")],
            [InlineKeyboardButton("🏁 Done", callback_data="done_shopping")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            summary_message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return REVIEWING_CART

    async def view_full_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Show detailed cart contents."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired.")
            return ConversationHandler.END

        session = self.user_sessions[chat_id]
        cart = session.get('cart_summary', {})

        cart_message = "🛒 **Your Ocado Cart**\n\n"

        if cart['items']:
            for item in cart['items'][:10]:  # Show first 10 items
                cart_message += f"• {item['name']}\n"
                cart_message += f"  {item['price']} (qty: {item['quantity']})\n\n"

            if len(cart['items']) > 10:
                cart_message += f"_...and {len(cart['items']) - 10} more items_\n\n"
        else:
            cart_message += "_No items in cart_\n\n"

        if cart.get('subtotal'):
            cart_message += f"**Subtotal:** {cart['subtotal']}\n"
        if cart.get('total'):
            cart_message += f"**Total:** {cart['total']}\n"

        cart_message += "\n**Go to Ocado.com to review and checkout**"

        keyboard = [
            [InlineKeyboardButton("🏁 Done", callback_data="done_shopping")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            cart_message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return REVIEWING_CART

    async def checkout_redirect(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Provide link to checkout on Ocado."""
        query = update.callback_query
        await query.answer()

        message = """🌐 **Ready to Checkout**

Go to Ocado.com to complete your order:
https://www.ocado.com/webshop/trolley

You can:
• Review your cart
• Adjust quantities
• Select delivery slot
• Complete checkout

I've added the items for you! 🎉
"""

        keyboard = [
            [InlineKeyboardButton("🏁 Done", callback_data="done_shopping")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return REVIEWING_CART

    async def done_shopping(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """End the shopping session."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        # Clean up session
        if chat_id in self.user_sessions:
            del self.user_sessions[chat_id]

        await query.edit_message_text(
            "✅ Shopping session complete!\n\n"
            "Use /shop to start a new shopping session anytime."
        )

        return ConversationHandler.END

    async def cancel_shopping(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Cancel the shopping session."""
        # Handle both callback and message cancellation
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            chat_id = update.effective_chat.id

            # Clean up session
            if chat_id in self.user_sessions:
                del self.user_sessions[chat_id]

            await query.edit_message_text("🛑 Shopping cancelled.")
        else:
            chat_id = update.effective_chat.id

            # Clean up session
            if chat_id in self.user_sessions:
                del self.user_sessions[chat_id]

            await update.message.reply_text("🛑 Shopping cancelled. Use /shop to start again.")

        return ConversationHandler.END

    async def start_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Start feedback collection for new items."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired.")
            return ConversationHandler.END

        session = self.user_sessions[chat_id]
        order = session.get('order')

        if not order:
            await query.edit_message_text("No order found for feedback.")
            return ConversationHandler.END

        # Get items that need feedback
        feedback_items = self.intelligence.request_feedback(order)

        if not feedback_items:
            await query.edit_message_text(
                "All items are already rated! No feedback needed.\n\n"
                "Use /shop to start a new shopping session."
            )
            return ConversationHandler.END

        # Store feedback items in session
        session['feedback_items'] = feedback_items
        session['feedback_index'] = 0

        # Show first item
        return await self._show_feedback_item(query, session)

    async def _show_feedback_item(self, query, session) -> int:
        """Show feedback UI for current item."""
        feedback_items = session['feedback_items']
        index = session['feedback_index']

        if index >= len(feedback_items):
            # Done with all items
            await query.edit_message_text(
                "✅ **Thanks for the feedback!**\n\n"
                "I'll remember your preferences for next time.\n\n"
                "Use /shop to start a new shopping session."
            )
            return ConversationHandler.END

        item = feedback_items[index]

        message = f"**How was this item?**\n\n"
        message += f"**{item.name}**\n"
        if item.brand:
            message += f"Brand: {item.brand}\n"
        message += f"\n({index + 1} of {len(feedback_items)})"

        keyboard = [
            [
                InlineKeyboardButton("❤️ Loved it", callback_data=f"feedback_loved"),
                InlineKeyboardButton("👍 Liked it", callback_data=f"feedback_liked")
            ],
            [
                InlineKeyboardButton("😐 It was okay", callback_data=f"feedback_ok"),
                InlineKeyboardButton("👎 Disliked", callback_data=f"feedback_disliked")
            ],
            [InlineKeyboardButton("⏭️ Skip", callback_data="feedback_skip")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        return FEEDBACK

    async def handle_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Process feedback rating."""
        query = update.callback_query
        await query.answer()

        chat_id = update.effective_chat.id

        if chat_id not in self.user_sessions:
            await query.edit_message_text("Session expired.")
            return ConversationHandler.END

        session = self.user_sessions[chat_id]
        feedback_items = session.get('feedback_items', [])
        index = session.get('feedback_index', 0)

        if index >= len(feedback_items):
            return ConversationHandler.END

        item = feedback_items[index]

        # Parse rating from callback data
        callback_data = query.data
        if callback_data.startswith('feedback_'):
            rating = callback_data.replace('feedback_', '')

            if rating != 'skip':
                # Record feedback
                self.intelligence.record_feedback(item.name, rating)
                logger.info(f"Recorded feedback for {item.name}: {rating}")

        # Move to next item
        session['feedback_index'] = index + 1

        # Show next item
        return await self._show_feedback_item(query, session)
