# Grocery Getter: Meal Planning & Eating Habits Requirements

## Overview
User feedback and requirements gathered through structured interviews about meal planning, grocery shopping, and cooking habits for two-person household.

---

## Core Problem Statement

**Goal:** Reduce the time and mental energy spent deciding what to cook, planning meals, and doing grocery shopping.

**Success Criteria:** Streamlined suggestions rather than zero planning, with recurring meals handled automatically and decisions reduced.

---

## Meal Planning Requirements

### Daily Meal Structure
- **Breakfasts:** Consistent/identical daily (not requiring planning)
  - Primary: Homemade peanut/almond butter and banana cake with yogurt and fruit
  - Fallback: Granola with same sides
  
- **Lunches:** Larger batch-cooked meals prepared on Sunday and midweek
  - Eaten over multiple days (typically 3-4 day blocks)
  - Primary meal planning focus

- **Dinners:** Lighter, smaller portions
  - Simple items, often broth-based or minimal prep
  - Secondary planning focus

### Cooking Schedule
- **Batch cooking:** Sunday + midweek (2 cook sessions per week)
- **Meal duration:** Each batch lasts 3-5 days for lunch
- **Variety:** Increase variety without increasing effort

### Recipe Management

#### Recipe Sources (Heterogeneous)
- Familiar conversational references (e.g., "the chili we always make")
- External URLs (e.g., New York Times recipes) — scraping supported
- Personal recipe library (to be built)

#### Recipe Database Requirements
- Structured storage with tags, ingredients, and instructions
- Ingredient parsing and normalization
- Difficulty/effort categorization (simple/low-effort preferred)
- Cooking time and batch size tracking

#### Recipe Selection Principles
- **Prefer:** Simple, low-effort recipes with relatively few ingredients
- **Avoid:** Obscure ingredients unlikely to be reused
- **Allow:** Occasional more complex cooking on weekends
- **Goal:** Ingredient reusability across recipes (avoid waste)

---

## Grocery Shopping & Inventory

### Shopping Frequency & Locations
- **Primary:** Midweek Tesco or Ocado shopping (~1 major shop/week)
- **Secondary:** Saturday farmer's market for produce and meat
- **Tertiary:** Occasional emergency or specialty runs to Waitrose

### Grocery List Generation
- Intelligent list generation from planned meals
- Order everything except produce (separate farmer's market run)
- Loose awareness of current inventory
- High customizability (user can adjust before checkout)

### Pantry Management
- **Build:** Usable core pantry (e.g., spices, staples)
- **Avoid:** One-off specialty ingredients that create waste
- **Track:** Ingredients currently in stock (for recipe suggestions)
- **Inventory awareness:** Integration with current inventory state

### Historical Data Mining
- **Ocado order history:** Mine past orders to infer preferences
- **Receipts:** Use saved receipts to identify patterns before onboarding
- **Purpose:** Inform better interview questions; build user model

---

## Multi-Person Preferences & Customization

### Two-Person Household
- Meals planned for 2 people
- Different preferences/dietary needs handled explicitly

### Preference Handling
- **Onboarding:** Separate interviews for each person
- **Ad hoc feedback:** Changes captured in real-time
  - **Short-term:** e.g., "no meat this week"
  - **Long-term:** e.g., "higher protein," "higher calories"

### Memory & Persistence
- Preferences stored in system memory
- Relevance determines whether changes are temporary or persistent
- Easy to update/revise preferences over time

---

## Advanced Features (Phase 2+)

### Layered Value Propositions
1. **Budget Awareness:** Track spending per meal/week
2. **Waste Reduction:** Track unused ingredients; suggest recipes to use them
3. **Seasonal Suggestions:** Adjust recipes and shopping based on seasonal ingredients
4. **Cost Optimization:** Suggest cheaper alternatives while maintaining preferences
5. **Nutrition Tracking:** Optional macro/micro nutrient awareness per meal

### Data Leverage
All features should leverage preference data and purchase history to provide increasingly personalized recommendations.

---

## Technical Requirements (Inferred)

### Data Model
- **Recipes:** ID, name, ingredients (with quantities), instructions, source, tags, difficulty, cook time, batch size
- **Ingredients:** Name, unit (g/ml/piece), pantry status (on hand/needed), category (protein/vegetable/spice/etc.)
- **Users:** Name, dietary preferences, allergies, likes/dislikes, calorie targets, protein targets
- **Meals:** Date, type (breakfast/lunch/dinner), recipe, servings, users eating
- **Shopping:** Date, location, items, cost, receipt URL or data
- **Preferences:** User, ingredient/recipe, sentiment (like/dislike/neutral), persistence (temporary/permanent)

### Core Workflows
1. **Onboarding:** Interview both users, mine historical data (Ocado/receipts), build preference model
2. **Meal Planning:** Suggest recipes based on preferences, batch-cook schedule, and variety goals
3. **Shopping List:** Generate list, deduplicate, categorize by store, allow manual edits
4. **Feedback Loop:** Capture ad hoc preferences, update recipes/ingredients, learn over time

---

## Success Metrics

- **Time saved:** Reduce meal planning time to < 15 min/week
- **Decision fatigue:** Decrease "what should we cook?" questions
- **Recipe reuse:** Increase ingredient overlap across planned meals (waste reduction)
- **Satisfaction:** Both users feel variety increases without effort increasing
- **Adoption:** System used weekly without friction

---

## Open Questions / Future Refinement

- How often should meal plans be generated/reviewed? (weekly? bi-weekly?)
- What's the acceptable range for repeat meals per month?
- Should the system suggest seasonal recipes proactively, or only on demand?
- How granular should inventory tracking be? (full pantry audit or high-level?)
- Should the system integrate with Tesco/Ocado APIs for real-time pricing?
- How to handle dietary restrictions or one-off aversions (e.g., "tired of chili this week")?

---

## Document History
- Created: 2026-01-23
- Based on: User interview feedback (q&a format)
- Status: Requirements frozen for MVP; Phase 2+ features TBD
