# Intelligence & Memory Implementation Plan

## Current State

**✅ Already Built:**
- Product state machine (unknown → trial → approved → staple → disliked)
- ProductPreference model (brand, size, must_have, must_avoid)
- ShoppingIntelligence service with analysis methods
- Memory structure (.claude/ directory with preferences.md, household.md, etc.)
- Basic integration in shopping_handler.py

**❌ Not Yet Working:**
- Intelligence is initialized but not actively learning
- Memory files are empty (no products stored)
- No smart recommendations during shopping
- No auto-approval of staples
- No feedback loop completing the learning cycle
- No ingredient checking (e.g., "no nitrates" for ham)

## Implementation Phases

### Phase 1: Basic Learning Loop ⭐ START HERE
Make the system actually learn from each shopping session.

**Tasks:**
1. After product selection, save selected products to memory
2. Track purchase frequency (unknown → trial after 1st purchase)
3. After 2nd purchase, prompt: "Keep buying this?" (trial → approved)
4. After 4th purchase, mark as staple
5. Test with a full shopping session

**Files to modify:**
- `shopping_handler.py`: After product selection confirmation
- `shopping_intelligence.py`: Enhance `record_order()`
- `claude_md_manager.py`: Ensure products are actually saved

### Phase 2: Smart Product Matching
Use learned preferences during product selection.

**Tasks:**
1. When showing product options, highlight previously bought items
2. Show product state (🆕 unknown, 🔄 trial, ✅ approved, ⭐ staple)
3. Auto-select staples (with option to change)
4. Warn about disliked products
5. Show brand preferences

**UI Changes:**
- Product cards show state badges
- "You bought this before" indicator
- "Your usual choice" for staples

### Phase 3: Detailed Preferences (Must-Have/Must-Avoid)
Implement ingredient checking and detailed prefs.

**Tasks:**
1. Add command: `/setpref ham` → "What should I know about ham?"
2. User: "No nitrates, girlfriend's preference"
3. Store in ProductPreference.must_avoid = ["nitrates"]
4. During selection, scan product names/descriptions
5. Flag products: "⚠️ Contains nitrates - you usually avoid this"

**Example:**
```
User selects ham options:
1. ✅ Parma Ham (No Nitrates) - Your preference
2. ⚠️ Honey Ham - Contains nitrates (avoid)
3. Black Forest Ham
```

### Phase 4: Budget Intelligence
Track spending and provide warnings.

**Tasks:**
1. Track typical weekly spend from history
2. During cart review, show: "£95 (£5 over usual £90)"
3. Implement thresholds:
   - 10% over: "ℹ️ Slightly higher than usual"
   - 25% over: "⚠️ Confirm: This is £112, usually £90"
   - 50% over: "🛑 Review: This is £135, usually £90"

### Phase 5: Staples Management
Auto-reorder and reminders.

**Tasks:**
1. Mark frequently bought items as staples
2. Track "reorder_after_weeks"
3. Proactive reminders: "Haven't bought oat milk in 2 weeks, add to list?"
4. Quick-add staples: `/addstaples` shows all staples with checkboxes

### Phase 6: Substitution Rules
Handle out-of-stock intelligently.

**Tasks:**
1. Store substitution preferences
2. If product unavailable: "Oatly Barista out of stock. Try Minor Figures? (your 2nd choice)"
3. Learn from substitutions: "You bought Minor Figures, add as acceptable alternative?"

## Immediate Next Steps

**Let's start with Phase 1 - Basic Learning Loop:**

1. **Save Products After Selection**
   - When user confirms products, save to preferences.md
   - Include: name, brand (from product name), price, date

2. **Display State During Next Shopping**
   - Read preferences.md before showing options
   - Show indicator if product was bought before

3. **Simple State Transitions**
   - 1st purchase: unknown → trial
   - 2nd purchase: ask "Keep buying X?" → approved
   - 4+ purchases: → staple

**Test Scenario:**
```
Session 1:
User: oat milk
Bot: Shows options
User: Selects "Oatly Barista"
Bot: Saves to memory as "trial"

Session 2 (next week):
User: oat milk
Bot: Shows options with "🔄 Oatly Barista (you tried this before)"
User: Selects it again
Bot: "Keep buying Oatly Barista regularly? Yes/No"
User: Yes
Bot: Saves as "approved"

Session 5:
Bot: Auto-marks as "staple" after 4th purchase
Next time shows: "⭐ Oatly Barista (your usual)"
```

## Questions for You

1. **Where to start?** Phase 1 (basic learning loop)?
2. **Priority features?** What's most important to you:
   - Ingredient checking (no nitrates)?
   - Budget tracking?
   - Staples auto-reorder?
3. **UI preferences?** How should learned info be displayed during shopping?
4. **Learning pace?** Should it learn fast (1-2 purchases) or slow (3-4)?

Let me know and I'll start implementing!
