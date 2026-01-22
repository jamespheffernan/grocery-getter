# Fix: Duplicate Search Issue

## Problem
Background searches were running when items were added, but `/done` would re-search everything because:
1. Background tasks were fire-and-forget (`asyncio.create_task()` without tracking)
2. When `/done` checked the cache, tasks hadn't completed yet
3. Cache was empty, so it re-searched all items

## Root Cause
```python
# Old buggy flow:
asyncio.create_task(search_items())  # Fire and forget
# ... user immediately hits /done ...
# Cache is still empty! Re-search everything.
```

## Solution
Track background tasks and wait for them to complete before checking cache:

### 1. Track Background Tasks
```python
session = {
    'pending_tasks': []  # NEW: Track running tasks
}

# When adding items:
task = asyncio.create_task(search_and_cache(items))
session['pending_tasks'].append(task)  # Track it!
```

### 2. Wait Before Checking Cache
```python
# In done_collecting():
pending_tasks = session['pending_tasks']
if pending_tasks:
    # Check if still running
    still_running = [t for t in pending_tasks if not t.done()]
    if still_running:
        await update.message.reply_text("⏳ Finishing up...")

    # Wait for completion
    await asyncio.gather(*pending_tasks)
    session['pending_tasks'] = []

# NOW cache is populated, no re-search needed!
products_found = session['products_found']  # ✓ Has data
```

## Result

### Before (Buggy)
```
User: bread       → Background: search "bread"
User: milk        → Background: search "milk"
User: /done       → Cache empty, re-search "bread", "milk" ❌
Total: 4 searches (2 duplicates)
```

### After (Fixed)
```
User: bread       → Background: search "bread"
User: milk        → Background: search "milk"
User: /done       → Wait for background → Cache ready ✓
Total: 2 searches (no duplicates)
```

## User Experience

### Scenario 1: Impatient User (immediate /done)
```
User: bread, milk, eggs
Bot: ✓ Added 3 items
[Background tasks running...]

User: /done
Bot: ⏳ Finishing up background searches...
     [Waits ~2-3 seconds for tasks to complete]
Bot: ✨ All 3 items ready instantly!
```
**No re-search! Just waits for background tasks to finish.**

### Scenario 2: Patient User (waits before /done)
```
User: bread, milk, eggs
Bot: ✓ Added 3 items
[Background tasks running...]
[User waits 5 seconds thinking...]
[Background tasks complete]

User: /done
Bot: ✨ All 3 items ready instantly!
     [Truly instant - no waiting at all!]
```
**No re-search! Tasks already done, zero wait.**

## Testing

Run the test to verify:
```bash
python3 test_no_duplicate_search.py
```

Expected output:
```
SEARCH STATISTICS
  bread: 1 search(es) ✓ GOOD
  milk: 1 search(es) ✓ GOOD
  eggs: 1 search(es) ✓ GOOD

✅ PASS: Each item searched exactly once!
```

## Code Changes

**File:** `src/bot/shopping_handler.py`

1. Added `'pending_tasks': []` to session initialization
2. Track tasks when starting background search:
   ```python
   task = asyncio.create_task(self._search_and_cache_items(session, new_items))
   session['pending_tasks'].append(task)
   ```
3. Wait for tasks in `done_collecting()`:
   ```python
   pending_tasks = session.get('pending_tasks', [])
   if pending_tasks:
       still_running = [t for t in pending_tasks if not t.done()]
       if still_running:
           await update.message.reply_text("⏳ Finishing up...")
       await asyncio.gather(*pending_tasks)
       session['pending_tasks'] = []
   ```

## Performance Impact

| Scenario | Old Buggy | New Fixed |
|----------|-----------|-----------|
| Impatient user (instant /done) | 2x searches (duplicates) | 1x search (waits for bg) |
| Patient user (5s wait) | 2x searches (duplicates) | 1x search (instant) |

**Result:** No more duplicate searches! Each item searched exactly once.
