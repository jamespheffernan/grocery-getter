# Conversational Orchestrator - Talk to Claude!

## The Problem (Before)

The bot was rigid, command-driven, and didn't actually answer questions:

```
You: "Do I have items in my cart?"
Bot: [Dumps entire status template]

You: "Show cart"
Bot: [Dumps status template again]
```

It felt like filling out forms, not having a conversation.

## The Solution (Now)

**Every message goes to Claude API with tool calling.** The bot now feels like talking to Claude directly.

## Example Conversations

### Shopping Naturally

```
You: "lets go shopping"
Claude: "Great! What do you need?"

You: "my staples and some chocolate"
Claude: "Got it! I'm adding your 3 staples (Oat Milk, Yogurt, Eggs) plus chocolate to the list. Anything else?"

You: "that's it"
Claude: "Perfect! Searching for products now..."
[Shows product selection UI]

You: "actually remove the eggs"
Claude: "Removed eggs from your list. You now have 3 items: Oat Milk, Yogurt, and chocolate."
```

### Asking Questions

```
You: "do i have items in my cart"
Claude: "Let me check... Your Ocado cart currently has 12 items totaling £67.42. The most recent additions were sourdough bread and oat milk from yesterday."

You: "what's my budget like"
Claude: "You've spent about £72/week recently (last 4 weeks), which is under your ~£90 target. You're doing well!"

You: "show me recent orders"
Claude: "Here are your last 3 orders:
• Jan 5: £82.50 (15 items) - oat milk, eggs, bread...
• Dec 28: £95.20 (18 items) - coffee, yogurt, tomatoes...
• Dec 21: £78.90 (14 items) - milk, cheese, ham..."
```

### Context-Aware Follow-ups

```
You: "what staples are due"
Claude: "You have 3 staples due for reorder:
🔴 Oat Milk (3 weeks since last order)
🔴 Greek Yogurt (2 weeks)
🟡 Eggs (due in 2 days)"

You: "add those"
Claude: "Added all 3 staples to your shopping list! Ready to search for products?"

You: "also get some coffee"
Claude: "Added coffee. You now have 4 items. Shall I start searching?"

You: "yes"
Claude: "Searching for products now..."
[Shows product selection]
```

### Product Information

```
You: "what oat milk do i usually buy"
Claude: "You usually get **Oatly Barista Edition** (1L). You've bought it 8 times, last on Jan 5th. It's one of your staples and costs around £2.50."

You: "is there a cheaper option"
Claude: "Let me search for oat milk alternatives... [searches] Yes! M&S Plant Kitchen Oat Drink is £1.80 (28% cheaper). Would you like to try it?"
```

### Natural Cancellation

```
You: "lets shop"
Claude: "Great! What do you need?"

You: "nevermind cancel"
Claude: "No problem, cancelled. Let me know when you want to shop again!"
```

## Architecture

### Core Components

1. **ConversationOrchestrator** (`src/services/conversation_orchestrator.py`)
   - Maintains conversation history (last 20 messages)
   - Calls Claude API with tool definitions
   - Executes tools when Claude requests them
   - Returns responses + UI needs

2. **Tools Claude Can Use** (10 tools):
   - `check_cart()` - See Ocado cart contents
   - `add_items_to_list()` - Add items to shopping list
   - `search_and_show_products()` - Start product selection UI
   - `check_staples_due()` - Get due staples
   - `get_budget_summary()` - Budget insights
   - `view_order_history()` - Recent orders
   - `get_product_info()` - Product details
   - `list_all_staples()` - All configured staples
   - `remove_items_from_list()` - Remove items
   - `get_shopping_list_status()` - Current list

3. **System Prompt** - Gives Claude personality & context:
   - Friendly but concise (3-4 sentences)
   - Context-aware (sees history)
   - Proactive (offers suggestions)
   - Smart (uses tools appropriately)

### How It Works

```
User message
    ↓
Orchestrator adds to conversation history
    ↓
Call Claude API with:
  - System prompt
  - Conversation history
  - Tool definitions
    ↓
Claude responds with:
  - Text response OR
  - Tool call(s)
    ↓
If tool calls:
  - Execute tool(s)
  - Add results to history
  - Call Claude again for final response
    ↓
Return to user:
  - Text response
  - + UI if needed (product selection)
```

### Tool Call Example

```json
User: "what staples are due"

Claude decides: "I need to check staples"
Tool call: check_staples_due(buffer_days=3)

Tool returns: {
  "due": [
    {"name": "Oat Milk", "last_ordered_days": 21, "status": "due"},
    {"name": "Greek Yogurt", "last_ordered_days": 14, "status": "due"}
  ],
  "soon": [
    {"name": "Eggs", "last_ordered_days": 5, "status": "soon"}
  ],
  "total_due": 3
}

Claude synthesizes: "You have 3 staples due for reorder:
🔴 Oat Milk (3 weeks since last order)
🔴 Greek Yogurt (2 weeks)
🟡 Eggs (due in 2 days)"
```

## Cost Analysis

### Using Claude 3.5 Sonnet

**Per Message:**
- Input: ~500 tokens (history + prompt + tools) = $0.0015
- Output: ~100 tokens (response) = $0.0015
- **Total: ~$0.003 per message** (0.3 cents)

**With Tool Calls:**
- Initial call: $0.003
- Tool execution: instant
- Follow-up call: $0.003
- **Total: ~$0.006 per message with tools** (0.6 cents)

**Expected Usage:**
- Casual user: 20 messages/week = $0.12/week = **$0.50/month**
- Active user: 50 messages/week = $0.30/week = **$1.20/month**

**Comparison to Before:**
- Intent detection only: $0.0001/message
- But: Rigid, frustrating, limited usefulness
- Now: 30x cost, but **1000x better experience**

**Value Proposition:**
- $1/month for conversational AI assistant
- Learns preferences
- Answers questions naturally
- Saves 10+ minutes per shop
- **Worth it!**

## Implementation Details

### Conversation History Management

```python
# Stored per chat_id
conversations[chat_id] = [
    {"role": "user", "content": "what's in my cart"},
    {"role": "assistant", "content": [...]},
    {"role": "user", "content": "add oat milk"},
    {"role": "assistant", "content": [...]}
]

# Automatically trimmed to last 20 messages
# Keeps context while controlling cost
```

### System Prompt (Dynamic)

```python
def get_system_prompt(self):
    # Gets current context
    staples = self.memory.get_staples()
    budget = household.get('budget')

    return f"""You are a helpful grocery shopping assistant.

**Current Context:**
- Staples: {staples_list}
- Weekly Budget: £{budget}
- Products Tracked: {product_count}

**Your Personality:**
- Conversational and friendly, but concise
- Proactive: offer suggestions
- Smart: use context
- Helpful: explain actions

**Guidelines:**
- Answer questions directly
- Use tools when needed
- Keep responses under 3-4 sentences
- Don't use commands - talk naturally
- Reference conversation history
"""
```

### Tool Execution Flow

1. **User sends message** → Added to history
2. **Claude API called** → Returns response or tool_use
3. **If tool_use**:
   - Execute tool (async)
   - Add result to history
   - Call Claude again → Final response
4. **Return response** → User sees natural answer

### Product Selection UI

When Claude calls `search_and_show_products()`:
1. Tool returns "ready_for_selection"
2. Orchestrator sets `needs_ui = True`
3. Bot triggers shopping handler's product selection flow
4. User sees images and inline buttons (existing UI)
5. After selection, conversation continues

## Benefits Over Old System

| Feature | Before (Intent Detection) | Now (Orchestrator) |
|---------|--------------------------|-------------------|
| Answers questions | ❌ No | ✅ Yes |
| Context-aware | ❌ No | ✅ Yes |
| Remembers conversation | ❌ No | ✅ Yes |
| Handles follow-ups | ❌ No | ✅ Yes |
| Natural language | ⚠️ Limited | ✅ Full |
| Tool calling | ❌ No | ✅ Yes |
| Cost per message | $0.0001 | $0.003-0.006 |
| User experience | 2/10 | 9/10 |

## Advanced Features

### Multi-Turn Tool Calling

```
You: "add my staples and check my budget"

Claude:
1. Calls check_staples_due()
2. Calls add_items_to_list()
3. Calls get_budget_summary()

Responds: "Added 3 staples (Oat Milk, Yogurt, Eggs) to your list. Your budget looks good - you've spent £72/week recently, under your £90 target. Ready to search for products?"
```

### Context Retention

```
You: "what did I order last week"
Claude: "Last week (Jan 5) you ordered 15 items for £82.50..."

You: "and before that"
Claude: "The order before that was Dec 28: £95.20 with 18 items..."

You: "why was that one more expensive"
Claude: "That order included coffee (£8.50) and premium cheese (£6.20) which weren't in the Jan 5 order."
```

### Proactive Suggestions

```
You: "lets shop"
Claude: "Great! What do you need? By the way, 3 of your staples are due for reorder - should I add those?"

You: "yes"
Claude: "Added Oat Milk, Yogurt, and Eggs. What else?"
```

## Testing

### Unit Tests (Tool Execution)

```bash
pytest tests/test_conversation_orchestrator.py
```

Tests:
- Tool schema validation
- Tool execution
- Conversation history management
- Error handling

### Integration Tests (Full Flow)

```python
# Test conversational flow
messages = [
    "what's in my cart",
    "add oat milk and eggs",
    "actually remove the eggs",
    "search for products"
]

for msg in messages:
    result = await orchestrator.process_message(chat_id, msg, context)
    assert result["response"]  # Got response
    # Verify tool calls if expected
```

### Manual Testing

1. Start bot: `python src/main.py`
2. Send natural messages
3. Verify Claude responds appropriately
4. Check tool execution logs
5. Verify conversation memory works

## Migration Notes

### What Changed

✅ **Added:**
- `ConversationOrchestrator` class
- 10 tool definitions
- Dynamic system prompt
- Conversation history storage

✅ **Modified:**
- `GroceryBot.__init__()` - Initialize orchestrator
- `GroceryBot.handle_message()` - Use orchestrator instead of intent detector
- Welcome and help messages - Emphasize conversational nature

✅ **Kept:**
- Shopping handler (product selection UI)
- All memory management
- Budget/staples intelligence
- Command handlers (/status, /budget, etc.)

### Backward Compatibility

- Commands still work (`/shop`, `/status`, etc.)
- Intent detector kept for fallback (if API fails)
- Existing shopping flow unchanged
- Product selection UI identical

### Configuration

No config changes needed! Just ensure:
```bash
# .env
ANTHROPIC_API_KEY=sk-ant-...  # Required
```

## Future Enhancements

1. **Voice Messages** - Transcribe and process
2. **Image Recognition** - "Add whatever this is" with photo
3. **Meal Planning** - "Plan meals for this week"
4. **Smart Scheduling** - "Order my staples every Tuesday"
5. **Price Alerts** - "Tell me when oat milk goes on sale"
6. **Recipe Suggestions** - "What can I make with what I have?"

## Summary

The bot now feels like **talking to Claude directly**:
- ✅ Natural conversation
- ✅ Answers questions accurately
- ✅ Remembers context
- ✅ Uses tools when needed
- ✅ Proactive and helpful
- ✅ Reasonable cost (~$1/month)

**From rigid command bot → Conversational AI assistant**

Cost: ~$1/month per active user
Experience: 10x better
Worth it: Absolutely! 🎉
