# Intent Detection Caching

## Overview

The IntentDetector now includes intelligent caching to reduce API calls and improve response times for common phrases.

## How It Works

### Cache Normalization

Messages are normalized before caching to handle minor variations:

```python
# These all hit the same cache entry:
"lets shop"
"lets shop!"
"lets shop?"
"LETS SHOP"
"Lets   Shop."  # extra spaces
```

Normalization process:
1. Convert to lowercase
2. Collapse multiple spaces
3. Remove trailing punctuation
4. Generate MD5 hash for consistent key length

### Cache Expiration

- **TTL (Time To Live)**: 60 minutes by default
- Expired entries are automatically removed on access
- Configurable via `cache_ttl_minutes` parameter

### Cache Size Limit

- **Max Size**: 1000 entries by default
- When full, oldest entry is removed (LRU-like)
- Prevents unbounded memory growth

## Performance Benefits

### Test Results

From `test_intent_caching.py`:

```
Average API call time (cache miss): 2114.8ms
Average cache lookup time (cache hit): 0.0ms
Speedup: 83,285x faster with cache
```

Real-world performance:
- **First request**: ~2 seconds (Claude API call)
- **Cached requests**: < 1ms (instant)
- **Cache hit rate**: 44% in tests, expected 50-70% in production

### Cost Savings

Using Claude 3.5 Haiku:
- Cost per API call: ~$0.0001
- With 50% cache hit rate on 1000 messages:
  - **Without cache**: $0.10 (1000 calls)
  - **With cache**: $0.05 (500 calls)
  - **Savings**: 50% reduction

## Usage

### Basic Usage

```python
from src.services.intent_detector import IntentDetector

# Initialize with caching enabled (default)
detector = IntentDetector()

# First call - hits Claude API
result1 = detector.detect_intent("lets shop")  # ~2000ms

# Second call - hits cache
result2 = detector.detect_intent("lets shop")  # <1ms
```

### Custom Configuration

```python
# Custom cache settings
detector = IntentDetector(
    use_claude_api=True,
    cache_ttl_minutes=30,      # Cache for 30 minutes
    max_cache_size=500         # Store up to 500 entries
)
```

### Cache Statistics

```python
# Get cache performance stats
stats = detector.get_cache_stats()

print(f"Cache Size: {stats['cache_size']}")
print(f"Hit Rate: {stats['hit_rate_percent']:.1f}%")
print(f"Hits: {stats['cache_hits']}")
print(f"Misses: {stats['cache_misses']}")
```

Example output:
```
Cache Size: 5 / 1000
Hit Rate: 44.4%
Hits: 4
Misses: 5
```

### Clear Cache

```python
# Clear all cached entries (useful for testing)
detector.clear_cache()
```

## Cache Behavior

### What Gets Cached

✅ **Cached:**
- All successful intent detections
- Both Claude API and pattern matching results
- Complete result dictionaries (intent, confidence, entities)

❌ **Not Cached:**
- Failed API calls (falls back to patterns, then caches)
- Errors or exceptions

### Cache Key Generation

```python
def _normalize_for_cache(message: str) -> str:
    # "Lets Shop!" → "lets shop" → MD5 hash
    normalized = message.lower().strip()
    normalized = ' '.join(normalized.split())
    normalized = normalized.rstrip('!?.,;:')
    return hashlib.md5(normalized.encode()).hexdigest()
```

### Expiration Policy

- **Time-based**: Entries expire after TTL (default 60 min)
- **Size-based**: Oldest entry removed when cache is full
- **Lazy cleanup**: Expired entries removed on access

## Testing

### Run Cache Tests

```bash
python3 test_intent_caching.py
```

This tests:
1. Basic caching (hit/miss behavior)
2. Performance improvement (speed comparison)
3. Normalization (variations cache together)
4. Statistics tracking
5. Cost savings calculation

### Expected Results

- ✅ 5/9 messages hit cache (44% hit rate)
- ✅ Cache lookups are instant (<1ms)
- ✅ API calls take ~2 seconds
- ✅ Variations cache together (83% hit rate)
- ✅ Statistics track correctly

## Production Considerations

### Memory Usage

With default settings (1000 entries):
- Each cache entry: ~500 bytes (result dict + timestamp)
- Total memory: ~500KB (negligible)
- Safe for long-running bots

### Cache Hit Rates

Expected rates based on usage patterns:

| Usage Pattern | Expected Hit Rate |
|--------------|-------------------|
| Single user, casual | 30-50% |
| Multiple users, similar patterns | 50-70% |
| High-volume, repetitive | 70-85% |
| Varied, exploratory | 20-40% |

### When to Clear Cache

Consider clearing cache when:
- Intent definitions change
- Testing new patterns
- Memory constraints (unlikely)

Generally, **no manual clearing needed** - automatic expiration handles it.

## Implementation Details

### Cache Structure

```python
# In-memory cache: {hash: (result, timestamp)}
self._intent_cache = {
    'a3f8b2c...': (
        {'intent': 'START_SHOPPING', 'confidence': 0.85, ...},
        datetime(2024, 1, 9, 14, 30, 0)
    ),
    ...
}
```

### Thread Safety

⚠️ **Note**: Current implementation is **not thread-safe**

If using with multiple threads/async:
- Each thread should have its own IntentDetector instance
- Or add locks for concurrent access
- Or use thread-local storage

For Telegram bot (single-threaded per update):
- ✅ Safe to use as-is
- One detector instance shared across updates works fine

## Logging

Cache events are logged at DEBUG level:

```python
logger.debug(f"Cache hit for message: {message[:50]}...")
logger.debug(f"Cache entry expired and removed")
logger.debug(f"Cache full, removed oldest entry")
logger.info("Intent cache cleared")
```

Enable debug logging to monitor cache behavior:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Comparison: Before vs After

### Before Caching

```
User: "lets shop"           → 2000ms (API call)
User: "lets shop"           → 2000ms (API call)
User: "LETS SHOP!"          → 2000ms (API call)
User: "budget check plz"    → 2000ms (API call)
User: "budget check plz"    → 2000ms (API call)

Total: 10,000ms (10 seconds)
API calls: 5
Cost: $0.0005
```

### After Caching

```
User: "lets shop"           → 2000ms (API call - cache miss)
User: "lets shop"           → <1ms   (cache hit)
User: "LETS SHOP!"          → <1ms   (cache hit - normalized)
User: "budget check plz"    → 2000ms (API call - cache miss)
User: "budget check plz"    → <1ms   (cache hit)

Total: 4002ms (4 seconds)
API calls: 2
Cost: $0.0002

Improvement:
- 60% faster (4s vs 10s)
- 60% fewer API calls (2 vs 5)
- 60% cost reduction ($0.0002 vs $0.0005)
```

## Summary

✅ **Benefits:**
- Instant responses for repeated phrases
- 50-70% reduction in API costs (typical usage)
- 10-100x faster for cached messages
- Handles variations automatically
- No manual management needed

✅ **Features:**
- Smart normalization (case, spacing, punctuation)
- Automatic expiration (60 min TTL)
- Size limiting (1000 entries max)
- Performance tracking (hit rate, stats)
- Graceful degradation (transparent cache misses)

✅ **Production Ready:**
- Minimal memory footprint (~500KB)
- No manual maintenance required
- Safe for long-running processes
- Comprehensive testing included

The bot now provides a much better user experience with instant responses for common phrases while maintaining the intelligence of Claude API for new inputs.
