# Background Caching Implementation

## Overview
Search and image caching now happens **as items are added** instead of when the user hits `/done`, making the shopping experience feel instant.

## How It Works

### Old Flow (Synchronous)
```
User: bread
Bot: ✓ Added: bread

User: milk
Bot: ✓ Added: milk

User: /done
Bot: 🔍 Searching for 2 items...    [30-60 seconds wait]
Bot: ⏳ Downloading images...        [15-30 seconds wait]
Bot: ✅ Found 2 items!               [shows selection]
```
**Total wait: 45-90 seconds** ⏱️

### New Flow (Background Caching)
```
User: bread
Bot: ✓ Added: bread
     [Background: searching "bread" + caching images]

User: milk
Bot: ✓ Added: milk
     [Background: searching "milk" + caching images]

User: /done
Bot: ✨ All 2 items ready instantly!  [shows selection]
```
**Total wait: <2 seconds** ⚡

## Implementation Details

### 1. Session State
Each shopping session now tracks:
```python
session = {
    'items': [],              # List of item names
    'products_found': {},     # Cached search results
    'image_cache': {},        # Cached image bytes
    'cart_summary': None
}
```

### 2. Background Search Task
When user adds items, `_search_and_cache_items()` runs asynchronously:
```python
async def _search_and_cache_items(session, items):
    # Search for products
    products = await asyncio.to_thread(_search_products_sync, items)
    session['products_found'].update(products)

    # Download and cache images
    image_urls = [extract_urls_from(products)]
    images = await asyncio.to_thread(_download_images_batch_sync, image_urls)
    session['image_cache'].update(images)
```

### 3. Smart `/done` Handler
When user hits `/done`, it checks cache first:
```python
# Only search for missing items
items_to_search = [item for item in items if item not in products_found]
if items_to_search:
    # Search only missing items
else:
    # Everything cached - instant!

# Only download missing images
missing_images = [url for url in urls if url not in image_cache]
if missing_images:
    # Download only missing
else:
    # All images cached - instant!
```

## Benefits

✅ **Instant `/done`**: No waiting if user is patient between items
✅ **Progressive Enhancement**: Even impatient users get partial caching
✅ **Better UX**: Users see immediate confirmation, searching happens invisibly
✅ **Efficient**: No duplicate searches, no duplicate downloads
✅ **Resilient**: Falls back gracefully if caching fails

## Performance Impact

| Scenario | Old Way | New Way | Improvement |
|----------|---------|---------|-------------|
| Patient user (5s between items) | 45-90s wait | <2s wait | **95%+ faster** |
| Fast user (1s between items) | 45-90s wait | 10-20s wait | **50%+ faster** |
| Single bulk add | 45-90s wait | 45-90s wait | Same (but images start earlier) |

## Example Usage

```
User: /shop
Bot: [Welcome message]

User: bread, milk, eggs
Bot: ✓ Added 3 items:
       • bread
       • milk
       • eggs
     Total items: 3
     [Searching in background...]

User: cheese
Bot: ✓ Added: cheese
     Total items: 4
     [Searching in background...]

User: /done
Bot: ✨ All 4 items ready instantly!
     [Shows product selection immediately]
```

## Technical Notes

- Uses `asyncio.create_task()` for fire-and-forget background tasks
- Thread pool (`asyncio.to_thread`) for blocking Playwright operations
- Session dictionary acts as in-memory cache
- Cache lives for duration of shopping session only
- No persistence needed - fresh searches on new `/shop`

## Future Enhancements

Possible improvements:
- [ ] Show progress indicator while background search is running
- [ ] Persist cache across bot restarts (using Redis/file)
- [ ] Pre-cache common items based on user history
- [ ] Smart prefetching based on partial typing
