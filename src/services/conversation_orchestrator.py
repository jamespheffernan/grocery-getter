"""
Conversational orchestrator using Claude API with tool calling.
Makes the bot feel like talking to Claude directly.
"""

import logging
import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
import os

logger = logging.getLogger(__name__)


class ConversationOrchestrator:
    """
    Manages conversational flow using Claude API with tool calling.
    Maintains conversation history and executes tools.
    """

    def __init__(self, memory_manager):
        """
        Initialize orchestrator.

        Args:
            memory_manager: ClaudeMDManager instance for accessing data
        """
        self.memory = memory_manager

        # Import anthropic
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
            logger.info("Claude API initialized for conversation orchestration")
        except Exception as e:
            logger.error(f"Failed to initialize Claude API: {e}")
            raise

        # Conversation history by chat_id
        self.conversations: Dict[int, List[Dict]] = {}
        # Per-chat locks for thread-safe access (prevents concurrent messages in same chat)
        self._chat_locks: Dict[int, asyncio.Lock] = {}
        self._locks_lock = asyncio.Lock()  # Lock for creating new chat locks

        # Max messages to keep in history (to control cost)
        self.max_history = 20

    async def _get_chat_lock(self, chat_id: int) -> asyncio.Lock:
        """Get or create a lock for a specific chat."""
        if chat_id not in self._chat_locks:
            async with self._locks_lock:
                # Double-check after acquiring lock
                if chat_id not in self._chat_locks:
                    self._chat_locks[chat_id] = asyncio.Lock()
        return self._chat_locks[chat_id]

    def get_system_prompt(self) -> str:
        """
        Generate system prompt for Claude with rich context from memory.

        Includes key preferences, memories, and household context so Claude
        doesn't need to make tool calls for common information.
        """
        # Get rich context from memory
        key_prefs = self.memory.get_key_preferences_summary()
        household = self.memory.get_household_config()
        budget = household.get('budget', {}).get('typical_weekly_spend', 90)

        # Format staples
        staples_list = ', '.join(key_prefs['staples'][:8]) if key_prefs['staples'] else "none yet"
        if len(key_prefs['staples']) > 8:
            staples_list += f" (+{len(key_prefs['staples']) - 8} more)"

        # Format disliked products
        disliked_list = ', '.join(key_prefs['disliked']) if key_prefs['disliked'] else "none"

        # Format key product notes (important preferences)
        notes_section = ""
        if key_prefs['key_notes']:
            notes_items = [f"  - {name}: {note}" for name, note in list(key_prefs['key_notes'].items())[:5]]
            notes_section = "\n**Product Preferences I Know:**\n" + "\n".join(notes_items)

        # Format memories
        memories_section = ""
        if key_prefs['recent_memories']:
            memories_items = [f"  - {mem}" for mem in key_prefs['recent_memories']]
            memories_section = "\n**Things I Remember:**\n" + "\n".join(memories_items)

        return f"""You are a helpful grocery shopping assistant for Household Member A and Household Member B's household. You help with grocery shopping on Ocado, learn preferences through conversation, and get smarter over time.

**What I Know About This Household:**
- Staple products: {staples_list}
- Products to avoid: {disliked_list}
- Weekly budget: ~£{budget}
- Products tracked: {len(self.memory.get_all_products())}
{notes_section}
{memories_section}

**My Personality:**
- Conversational and friendly, but concise (3-4 sentences usually)
- I remember things! When I learn something new, I use remember_preference to save it
- I use my judgment to mark products as staples/liked/disliked based on patterns
- I proactively offer suggestions based on what I know

**How I Learn:**
- When users tell me preferences, I use remember_preference to save them
- When I notice patterns (bought 4+ times), I mark products as staples
- When users say they don't like something, I mark it disliked
- I add notes to products to remember important details

**Key Capabilities:**
1. **Shopping**: Build lists, search products, add to Ocado cart
2. **Learning**: Remember preferences, dietary needs, brand preferences
3. **Staples**: Track recurring items, remind when due
4. **Budget**: Monitor spending, give insights

**Guidelines:**
- Answer naturally, don't be robotic
- Use tools when needed, but don't over-tool-call
- When learning something new (preference, dislike, dietary need), remember it!
- Reference what I already know from context above
- When user wants to shop: add_items_to_list then search_and_show_products

**Important:**
- I can see conversation history - reference it naturally
- Don't ask questions I should already know the answer to (check my context above first)
- Be proactive: if I notice something worth remembering, save it"""

    def get_tools_schema(self) -> List[Dict[str, Any]]:
        """
        Define tools Claude can use.
        """
        return [
            {
                "name": "check_cart",
                "description": "Check what's currently in the user's Ocado cart. Shows items, quantities, and total cost.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "add_items_to_list",
                "description": "Add items to the shopping list (not yet in cart). Use this when user says what they want to buy. Takes a list of item names.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of item names to add (e.g., ['oat milk', 'eggs', 'coffee'])"
                        },
                        "include_due_staples": {
                            "type": "boolean",
                            "description": "Whether to automatically include staples that are due for reorder",
                            "default": False
                        }
                    },
                    "required": ["items"]
                }
            },
            {
                "name": "search_and_show_products",
                "description": "Search for products on Ocado and show options to user. Use this after items are added to list. This starts the interactive product selection flow.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "check_staples_due",
                "description": "Check which staples are due for reordering based on purchase history and reorder frequency.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "buffer_days": {
                            "type": "integer",
                            "description": "How many days before due date to include (default 3)",
                            "default": 3
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "get_budget_summary",
                "description": "Get spending summary and budget insights. Shows recent spending, weekly average, and budget status.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "weeks": {
                            "type": "integer",
                            "description": "Number of weeks to analyze (default 4)",
                            "default": 4
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "view_order_history",
                "description": "View recent order history with items and dates.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Number of recent orders to show (default 5)",
                            "default": 5
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "get_product_info",
                "description": "Get information about a specific product - what the user usually buys, preferences, purchase history.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "product_name": {
                            "type": "string",
                            "description": "Product name to look up (e.g., 'oat milk', 'eggs')"
                        }
                    },
                    "required": ["product_name"]
                }
            },
            {
                "name": "list_all_staples",
                "description": "List all configured staples with their reorder frequencies.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "remove_items_from_list",
                "description": "Remove items from the current shopping list (before they're added to cart).",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of item names to remove"
                        }
                    },
                    "required": ["items"]
                }
            },
            {
                "name": "get_shopping_list_status",
                "description": "Get the current shopping list items that haven't been added to cart yet.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "remember_preference",
                "description": "Remember something important about the household's preferences. Use this when you learn something worth remembering - dietary restrictions, brand preferences, cooking habits, shopping patterns, etc. Write naturally.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "memory": {
                            "type": "string",
                            "description": "What to remember, written naturally (e.g., 'Household Member B avoids nitrates in ham', 'They prefer organic eggs', 'Usually shop on Thursdays')"
                        },
                        "category": {
                            "type": "string",
                            "enum": ["dietary", "preference", "shopping", "cooking", "general"],
                            "description": "Category for the memory",
                            "default": "preference"
                        }
                    },
                    "required": ["memory"]
                }
            },
            {
                "name": "update_product_status",
                "description": "Update a product's status based on what you've learned. Use your judgment - if they've bought something 4+ times, it's probably a staple. If they say they didn't like something, mark it disliked.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "product_name": {
                            "type": "string",
                            "description": "Name of the product to update"
                        },
                        "status": {
                            "type": "string",
                            "enum": ["unknown", "trying", "liked", "staple", "disliked"],
                            "description": "New status for the product"
                        },
                        "notes": {
                            "type": "string",
                            "description": "Optional notes about preferences for this product"
                        }
                    },
                    "required": ["product_name", "status"]
                }
            },
            {
                "name": "search_memories",
                "description": "Search your memories for relevant information about preferences, dietary needs, or past conversations.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "What to search for (e.g., 'nitrates', 'organic', 'ham')"
                        }
                    },
                    "required": ["query"]
                }
            }
        ]

    async def process_message(self, chat_id: int, message: str, user_context: Dict = None) -> Dict[str, Any]:
        """
        Process a user message using Claude with tool calling.

        Args:
            chat_id: Telegram chat ID
            message: User's message text
            user_context: Additional context (shopping session, etc.)

        Returns:
            Dict with:
                - response: Claude's response text
                - tool_calls: List of tools that were called
                - needs_ui: Whether special UI is needed (product selection, etc.)
                - ui_type: Type of UI to show
        """
        # Get per-chat lock to prevent concurrent message processing for same chat
        chat_lock = await self._get_chat_lock(chat_id)

        async with chat_lock:
            # Initialize conversation history if needed
            if chat_id not in self.conversations:
                self.conversations[chat_id] = []

            # Add user message to history
            self.conversations[chat_id].append({
                "role": "user",
                "content": message
            })

            # Trim history if too long (keep recent messages)
            if len(self.conversations[chat_id]) > self.max_history:
                # Keep system context + recent messages
                self.conversations[chat_id] = self.conversations[chat_id][-self.max_history:]

        # Call Claude API with tools
        try:
            logger.info(f"Calling Claude API for chat {chat_id}...")
            async with chat_lock:
                response = self.client.messages.create(
                    model="claude-sonnet-4-5-20250929",  # Sonnet 4.5
                    max_tokens=1024,
                    system=self.get_system_prompt(),
                    tools=self.get_tools_schema(),
                    messages=self.conversations[chat_id]
                )
                logger.info(f"Claude API responded with {len(response.content)} blocks")

            # Process response
            result = {
                "response": "",
                "tool_calls": [],
                "needs_ui": False,
                "ui_type": None
            }

            # Build map of tool_use blocks for later reference
            tool_use_blocks = {}
            for block in response.content:
                if block.type == "tool_use":
                    tool_use_blocks[block.name] = block

            # Extract text and execute tool calls
            for block in response.content:
                if block.type == "text":
                    result["response"] += block.text
                elif block.type == "tool_use":
                    # Execute tool
                    tool_result = await self._execute_tool(
                        block.name,
                        block.input,
                        chat_id,
                        user_context
                    )

                    result["tool_calls"].append({
                        "name": block.name,
                        "input": block.input,
                        "result": tool_result,
                        "tool_use_id": block.id  # Store ID for later
                    })

                    # Check if tool requires special UI
                    if block.name == "search_and_show_products":
                        result["needs_ui"] = True
                        result["ui_type"] = "product_selection"

            # If tools were called, need to continue conversation with results
            if result["tool_calls"] and response.stop_reason == "tool_use":
                # Add assistant response to history
                self.conversations[chat_id].append({
                    "role": "assistant",
                    "content": response.content
                })

                # Add tool results to history
                tool_results = []
                for tool_call in result["tool_calls"]:
                    try:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_call["tool_use_id"],
                            "content": json.dumps(tool_call["result"], default=str)  # Use default=str for non-serializable objects
                        })
                    except Exception as e:
                        logger.error(f"Error serializing tool result for {tool_call['name']}: {e}")
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_call["tool_use_id"],
                            "content": json.dumps({"error": str(e)})
                        })

                self.conversations[chat_id].append({
                    "role": "user",
                    "content": tool_results
                })

                # Continue conversation to get Claude's response to tool results
                # Loop to handle multiple tool calls in sequence
                max_iterations = 5  # Prevent infinite loops
                iteration = 0

                while not result["needs_ui"] and iteration < max_iterations:
                    iteration += 1
                    logger.info(f"Making follow-up API call (iteration {iteration})...")

                    followup = self.client.messages.create(
                        model="claude-sonnet-4-5-20250929",  # Sonnet 4.5
                        max_tokens=1024,
                        system=self.get_system_prompt(),
                        tools=self.get_tools_schema(),
                        messages=self.conversations[chat_id]
                    )
                    logger.info(f"Follow-up API call complete, stop_reason={followup.stop_reason}")

                    # Add assistant response to history
                    self.conversations[chat_id].append({
                        "role": "assistant",
                        "content": followup.content
                    })

                    # Check if Claude wants to call more tools
                    if followup.stop_reason == "tool_use":
                        # Execute the new tools
                        new_tool_results = []
                        for block in followup.content:
                            if block.type == "tool_use":
                                logger.info(f"Executing additional tool: {block.name}")
                                tool_result = await self._execute_tool(
                                    block.name,
                                    block.input,
                                    chat_id,
                                    user_context
                                )
                                new_tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": json.dumps(tool_result, default=str)
                                })

                                # Check for UI needs
                                if block.name == "search_and_show_products":
                                    result["needs_ui"] = True
                                    result["ui_type"] = "product_selection"

                        # Add tool results to history
                        self.conversations[chat_id].append({
                            "role": "user",
                            "content": new_tool_results
                        })
                    else:
                        # No more tools, get final text response
                        for block in followup.content:
                            if block.type == "text":
                                result["response"] = block.text
                        break  # Exit loop

            else:
                # Add assistant response to history
                self.conversations[chat_id].append({
                    "role": "assistant",
                    "content": response.content
                })

            return result

        except Exception as e:
            logger.error(f"Error in Claude orchestrator: {e}")
            return {
                "response": "Sorry, I had trouble processing that. Could you try rephrasing?",
                "tool_calls": [],
                "needs_ui": False,
                "ui_type": None
            }

    async def _execute_tool(self, tool_name: str, tool_input: Dict, chat_id: int, user_context: Dict) -> Any:
        """
        Execute a tool and return results.

        Args:
            tool_name: Name of tool to execute
            tool_input: Tool parameters
            chat_id: Telegram chat ID
            user_context: Additional context

        Returns:
            Tool execution result
        """
        logger.info(f"Executing tool: {tool_name} with input: {tool_input}")
        try:
            if tool_name == "check_cart":
                return await self._tool_check_cart()

            elif tool_name == "add_items_to_list":
                return await self._tool_add_items_to_list(
                    tool_input.get("items", []),
                    tool_input.get("include_due_staples", False),
                    chat_id,
                    user_context
                )

            elif tool_name == "search_and_show_products":
                return await self._tool_search_and_show_products(chat_id, user_context)

            elif tool_name == "check_staples_due":
                return await self._tool_check_staples_due(
                    tool_input.get("buffer_days", 3)
                )

            elif tool_name == "get_budget_summary":
                return await self._tool_get_budget_summary(
                    tool_input.get("weeks", 4)
                )

            elif tool_name == "view_order_history":
                return await self._tool_view_order_history(
                    tool_input.get("limit", 5)
                )

            elif tool_name == "get_product_info":
                return await self._tool_get_product_info(
                    tool_input.get("product_name")
                )

            elif tool_name == "list_all_staples":
                return await self._tool_list_all_staples()

            elif tool_name == "remove_items_from_list":
                return await self._tool_remove_items_from_list(
                    tool_input.get("items", []),
                    chat_id,
                    user_context
                )

            elif tool_name == "get_shopping_list_status":
                return await self._tool_get_shopping_list_status(chat_id, user_context)

            elif tool_name == "remember_preference":
                return await self._tool_remember_preference(
                    tool_input.get("memory"),
                    tool_input.get("category", "preference")
                )

            elif tool_name == "update_product_status":
                return await self._tool_update_product_status(
                    tool_input.get("product_name"),
                    tool_input.get("status"),
                    tool_input.get("notes")
                )

            elif tool_name == "search_memories":
                return await self._tool_search_memories(
                    tool_input.get("query")
                )

            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {"error": str(e)}

    # Tool implementations (to be continued in next part)
    async def _tool_check_cart(self) -> Dict:
        """Check Ocado cart contents."""
        from src.stores.playwright_manager import PlaywrightManager
        from src.stores.ocado_store import OcadoStore

        try:
            with PlaywrightManager(headless=True) as pm:
                if not pm.has_session("ocado"):
                    return {"error": "Not logged into Ocado. Run setup_auth.py first."}

                browser, context, page = pm.create_context(store_name="ocado")
                ocado = OcadoStore(pm)
                cart = ocado.view_cart(page)

                return {
                    "items": cart.get("items", []),
                    "item_count": len(cart.get("items", [])),
                    "subtotal": cart.get("subtotal"),
                    "total": cart.get("total")
                }
        except Exception as e:
            return {"error": str(e)}

    async def _tool_add_items_to_list(self, items: List[str], include_staples: bool, chat_id: int, user_context: Dict) -> Dict:
        """Add items to shopping list."""
        from src.bot.shopping_handler import ShoppingHandler

        # Get or create shopping session
        if not user_context or "shopping_handler" not in user_context:
            return {"error": "No active shopping session"}

        handler = user_context["shopping_handler"]

        # Get session
        import time
        if chat_id not in handler.user_sessions:
            handler.user_sessions[chat_id] = {
                'items': [],
                'products_found': {},
                'image_cache': {},
                'cart_summary': None,
                'pending_tasks': [],
                'last_activity': time.time()
            }
        else:
            handler.user_sessions[chat_id]['last_activity'] = time.time()

        session = handler.user_sessions[chat_id]

        # Add requested items
        session['items'].extend(items)

        # Add staples if requested
        added_staples = []
        if include_staples:
            from src.services.shopping_intelligence import ShoppingIntelligence
            intelligence = ShoppingIntelligence(self.memory)
            staples = intelligence.check_staples_due_for_reorder(buffer_days=3)
            due_staples = [s for s in staples if s['status'] in ['due', 'soon', 'new']]
            added_staples = [s['name'] for s in due_staples]
            session['items'].extend(added_staples)

        return {
            "items_added": items,
            "staples_added": added_staples,
            "total_items": len(session['items']),
            "shopping_list": session['items']
        }

    async def _tool_search_and_show_products(self, chat_id: int, user_context: Dict) -> Dict:
        """Trigger product search and selection UI."""
        if not user_context or "shopping_handler" not in user_context:
            return {"error": "No active shopping session"}

        handler = user_context["shopping_handler"]

        if chat_id not in handler.user_sessions:
            return {"error": "No items in shopping list"}

        session = handler.user_sessions[chat_id]
        item_count = len(session.get('items', []))

        return {
            "status": "ready_for_selection",
            "item_count": item_count,
            "message": "Starting product search and selection"
        }

    async def _tool_check_staples_due(self, buffer_days: int) -> Dict:
        """Check which staples are due."""
        from src.services.shopping_intelligence import ShoppingIntelligence

        intelligence = ShoppingIntelligence(self.memory)
        staples = intelligence.check_staples_due_for_reorder(buffer_days=buffer_days)

        due = [s for s in staples if s['status'] == 'due']
        soon = [s for s in staples if s['status'] == 'soon']
        new = [s for s in staples if s['status'] == 'new']

        return {
            "due": due,
            "soon": soon,
            "new": new,
            "total_due": len(due) + len(soon) + len(new)
        }

    async def _tool_get_budget_summary(self, weeks: int) -> Dict:
        """Get budget summary."""
        from src.services.shopping_intelligence import ShoppingIntelligence
        from datetime import timedelta

        intelligence = ShoppingIntelligence(self.memory)
        orders = self.memory.get_order_history()

        # Filter to recent weeks
        cutoff = datetime.now() - timedelta(weeks=weeks)
        recent_orders = [o for o in orders if o.date >= cutoff]

        if not recent_orders:
            return {"error": "No orders in this time period"}

        # Calculate spending
        total_spent = sum(o.total for o in recent_orders)
        avg_per_week = total_spent / weeks

        # Get budget target
        household = self.memory.get_household_config()
        budget_target = household.get('budget', {}).get('weekly_target', 90)

        return {
            "weeks_analyzed": weeks,
            "total_spent": total_spent,
            "avg_per_week": round(avg_per_week, 2),
            "budget_target": budget_target,
            "over_under": round(avg_per_week - budget_target, 2),
            "recent_orders_count": len(recent_orders)
        }

    async def _tool_view_order_history(self, limit: int) -> Dict:
        """View recent orders."""
        orders = self.memory.get_order_history()
        recent = sorted(orders, key=lambda o: o.date, reverse=True)[:limit]

        return {
            "orders": [
                {
                    "date": o.date.strftime("%Y-%m-%d"),
                    "store": o.store,
                    "total": o.total,
                    "item_count": len(o.items),
                    "items": [item.product_name for item in o.items[:5]]  # First 5 items
                }
                for o in recent
            ]
        }

    async def _tool_get_product_info(self, product_name: str) -> Dict:
        """Get product information."""
        products = self.memory.get_all_products()

        # Find matching product (case-insensitive)
        match = None
        for name, product in products.items():
            if product_name.lower() in name.lower() or name.lower() in product_name.lower():
                match = product
                break

        if not match:
            return {"found": False, "product_name": product_name}

        return {
            "found": True,
            "name": match.name,
            "brand": match.brand,
            "status": match.status,
            "purchase_count": match.purchase_count,
            "last_purchased": match.last_purchased.strftime("%Y-%m-%d") if match.last_purchased else None,
            "avg_price": match.avg_price
        }

    async def _tool_list_all_staples(self) -> Dict:
        """List all staples."""
        staples = self.memory.get_staples()
        return {
            "staples": [
                {
                    "name": s.name,
                    "reorder_after_weeks": s.reorder_after_weeks or 2
                }
                for s in staples
            ],
            "count": len(staples)
        }

    async def _tool_remove_items_from_list(self, items: List[str], chat_id: int, user_context: Dict) -> Dict:
        """Remove items from shopping list."""
        if not user_context or "shopping_handler" not in user_context:
            return {"error": "No active shopping session"}

        handler = user_context["shopping_handler"]

        if chat_id not in handler.user_sessions:
            return {"error": "No items in shopping list"}

        session = handler.user_sessions[chat_id]
        current_items = session.get('items', [])

        removed = []
        for item in items:
            # Case-insensitive removal
            for current in current_items:
                if item.lower() in current.lower() or current.lower() in item.lower():
                    session['items'].remove(current)
                    removed.append(current)
                    break

        return {
            "removed": removed,
            "remaining_items": session['items'],
            "remaining_count": len(session['items'])
        }

    async def _tool_get_shopping_list_status(self, chat_id: int, user_context: Dict) -> Dict:
        """Get current shopping list."""
        if not user_context or "shopping_handler" not in user_context:
            return {"items": [], "count": 0}

        handler = user_context["shopping_handler"]

        if chat_id not in handler.user_sessions:
            return {"items": [], "count": 0}

        session = handler.user_sessions[chat_id]
        items = session.get('items', [])

        return {
            "items": items,
            "count": len(items)
        }

    async def _tool_remember_preference(self, memory_content: str, category: str) -> Dict:
        """Remember a preference or fact about the household."""
        from src.memory.schemas import Memory

        memory = Memory(
            content=memory_content,
            category=category,
            source=f"conversation on {datetime.now().strftime('%Y-%m-%d')}"
        )

        self.memory.add_memory(memory)
        logger.info(f"Remembered: {memory_content} (category: {category})")

        return {
            "status": "remembered",
            "content": memory_content,
            "category": category
        }

    async def _tool_update_product_status(self, product_name: str, status: str, notes: Optional[str] = None) -> Dict:
        """Update a product's status based on Claude's judgment."""
        success = self.memory.update_product_status(product_name, status, notes)

        if success:
            logger.info(f"Updated product '{product_name}' to status '{status}'")
            return {
                "status": "updated",
                "product": product_name,
                "new_status": status,
                "notes": notes
            }
        else:
            return {
                "status": "not_found",
                "product": product_name,
                "message": "Product not found in preferences"
            }

    async def _tool_search_memories(self, query: str) -> Dict:
        """Search memories for relevant information."""
        memories = self.memory.search_memories(query)

        return {
            "query": query,
            "found": len(memories),
            "memories": [
                {
                    "content": m.content,
                    "category": m.category,
                    "created_at": m.created_at.strftime("%Y-%m-%d")
                }
                for m in memories
            ]
        }

    def clear_conversation(self, chat_id: int):
        """Clear conversation history for a chat."""
        if chat_id in self.conversations:
            del self.conversations[chat_id]
            logger.info(f"Cleared conversation history for chat {chat_id}")
