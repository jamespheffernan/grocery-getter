"""
Natural language intent detection for conversational bot interactions.
Uses Claude API for actual NLU instead of pattern matching.
"""

import re
import json
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import os

logger = logging.getLogger(__name__)


class IntentDetector:
    """Detects user intent from natural language messages."""

    def __init__(self, use_claude_api: bool = True, cache_ttl_minutes: int = 60, max_cache_size: int = 1000):
        """
        Initialize intent detector.

        Args:
            use_claude_api: If True, uses Claude API for real NLU. If False, falls back to patterns.
            cache_ttl_minutes: How long to cache results (default: 60 minutes)
            max_cache_size: Maximum number of cached entries (default: 1000)
        """
        self.use_claude_api = use_claude_api
        self.cache_ttl = timedelta(minutes=cache_ttl_minutes)
        self.max_cache_size = max_cache_size

        # Intent cache: {normalized_message: (result, timestamp)}
        self._intent_cache = {}
        self._cache_hits = 0
        self._cache_misses = 0

        # Try to import anthropic
        try:
            import anthropic
            self.anthropic = anthropic
            self.client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
            logger.info("Claude API available - using real NLU with caching")
        except (ImportError, Exception) as e:
            logger.warning(f"Claude API not available ({e}) - falling back to pattern matching")
            self.use_claude_api = False
            self.anthropic = None
            self.client = None

        # Define intent patterns as fallback (order matters - more specific first)
        self.intent_patterns = {
            'START_SHOPPING': [
                r'\b(let\'?s|time to|need to|want to|can we|should we)\s+(shop|order|buy|get)\b',
                r'\b(shop|shopping|groceries|grocery)\b.*\b(time|now|today)\b',
                r'\b(start|begin)\s+(shopping|ordering)\b',
                r'\bgo\s+shopping\b',
                r'\bget\s+groceries\b',
                r'\border\s+(?:some\s+)?(?:food|groceries)\b',
                r'\bmake\s+an?\s+order\b',
                r'\bbuy\s+(?:some\s+)?groceries\b',
            ],

            'VIEW_BUDGET': [
                r'\b(?:show|view|see|check|what\'?s).*budget\b',
                r'\bhow\s+much.*(?:spending|spent|spend)\b',
                r'\bbudget\s+(?:status|info|information|insights)\b',
                r'\bspending\s+(?:insights|analysis|trends)\b',
                r'\b(?:weekly|monthly)\s+spend(?:ing)?\b',
            ],

            'MANAGE_STAPLES': [
                r'\b(?:show|view|see|check|manage|configure).*staples?\b',
                r'\bstaples?\s+(?:status|list|management)\b',
                r'\bwhat\s+staples',
                r'\b(?:remove|configure)\s+staple',
                r'\bmake\s+[\w\s]+a\s+staple\b',
            ],

            'ADD_STAPLES': [
                r'\badd\s+(?:my\s+)?staples?\b',
                r'\binclude\s+(?:my\s+)?staples?\b',
                r'\b(?:order|buy|get)\s+(?:my\s+)?staples?\b',
                r'\bstaples?\s+(?:due|needed)\b',
                r'\bstaples?\s+to\s+(?:order|cart)\b',
                r'\bthrow\s+in\s+(?:my\s+)?staples?\b',
            ],

            'VIEW_STATUS': [
                r'\b(?:show|view|see|check|what\'?s).*(?:status|config|configuration|settings)\b',
                r'\bwhat.*(?:configured|set up|setup)\b',
                r'\bshow\s+(?:me\s+)?(?:everything|all)\b',
                r'\bcurrent\s+(?:status|settings|config)\b',
            ],

            'SET_PREFERENCES': [
                r'\bi\s+(?:don\'?t\s+like|hate|dislike|avoid)\s+\w+',
                r'\bprefer\s+\w+',
                r'\bavoid\s+\w+',
                r'\b(?:no|without)\s+\w+',
                r'\bmust\s+(?:have|be)\s+\w+',
                r'\bset\s+preference',
            ],

            'HELP': [
                r'\bhelp\b',
                r'\bwhat\s+can\s+you\s+do\b',
                r'\bhow\s+(?:do\s+(?:i|we)|does\s+this)\s+work\b',
                r'\bcommands?\b',
                r'\binstructions?\b',
            ],

            'GREETING': [
                r'^\s*(?:hi|hello|hey(?:\s+there)?|good\s+(?:morning|afternoon|evening))\s*[!.]?\s*$',
                r'^\s*(?:what\'?s up|how\s+are\s+you|howdy)\s*[!?.]?\s*$',
            ],
        }

    def detect_intent(self, message: str) -> Dict[str, Any]:
        """
        Detect intent from user message using Claude API or fallback to patterns.
        Uses caching to reduce API calls for common phrases.

        Args:
            message: User's text message

        Returns:
            Dictionary with:
                - intent: Detected intent name or None
                - confidence: Confidence score (0.0-1.0)
                - entities: Extracted entities from message
        """
        # Check cache first
        cache_key = self._normalize_for_cache(message)
        cached_result = self._get_from_cache(cache_key)
        if cached_result:
            self._cache_hits += 1
            logger.debug(f"Cache hit for message: {message[:50]}...")
            return cached_result

        self._cache_misses += 1

        # Try Claude API first if available
        if self.use_claude_api and self.client:
            try:
                result = self._detect_intent_with_claude(message)
                self._add_to_cache(cache_key, result)
                return result
            except Exception as e:
                logger.warning(f"Claude API intent detection failed: {e}, falling back to patterns")
                # Fall through to pattern matching

        # Fallback to pattern matching
        result = self._detect_intent_with_patterns(message)
        self._add_to_cache(cache_key, result)
        return result

    def _detect_intent_with_claude(self, message: str) -> Dict[str, Any]:
        """Use Claude API for real NLU."""
        prompt = f"""You are a grocery shopping assistant's intent classifier. Analyze the user's message and determine their intent.

User message: "{message}"

Available intents:
- START_SHOPPING: User wants to start shopping, order groceries, or buy items
- ADD_STAPLES: User wants to add their staples to an order (e.g., "add my staples", "include staples", "order my staples")
- VIEW_BUDGET: User wants to see spending, budget info, or financial insights
- MANAGE_STAPLES: User wants to see, manage, or configure staple items (NOT adding to order)
- VIEW_STATUS: User wants to see their configuration or current settings
- SET_PREFERENCES: User is expressing likes, dislikes, or preferences
- HELP: User wants help or to know what you can do
- GREETING: User is greeting you (hi, hello, etc.)
- NONE: Message doesn't match any intent (unrelated, unclear)

Also extract any relevant entities:
- For preferences: product name, ingredient to avoid, type (like/dislike/prefer/avoid)
- For staples: product name, action (add/remove)

Respond ONLY with valid JSON in this exact format:
{{
  "intent": "INTENT_NAME",
  "confidence": 0.95,
  "entities": {{"key": "value"}},
  "reasoning": "brief explanation"
}}"""

        response = self.client.messages.create(
            model="claude-3-5-haiku-20241022",  # Fast, cheap model for intent classification
            max_tokens=200,
            temperature=0,
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse response
        response_text = response.content[0].text.strip()

        # Extract JSON from response (might have markdown code blocks)
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        result = json.loads(response_text)

        # Convert NONE intent to None
        if result['intent'] == 'NONE':
            result['intent'] = None

        result['original_message'] = message
        logger.info(f"Claude detected intent: {result['intent']} (confidence: {result['confidence']})")

        return result

    def _detect_intent_with_patterns(self, message: str) -> Dict[str, Any]:
        """Fallback pattern-based intent detection."""
        message_lower = message.lower().strip()

        # Check each intent pattern
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    logger.info(f"Pattern detected intent: {intent} from message: {message[:50]}...")

                    # Extract entities based on intent
                    entities = self._extract_entities(intent, message_lower)

                    return {
                        'intent': intent,
                        'confidence': 0.7,  # Lower confidence for pattern match
                        'entities': entities,
                        'original_message': message
                    }

        # No intent detected
        logger.debug(f"No intent detected for message: {message[:50]}...")
        return {
            'intent': None,
            'confidence': 0.0,
            'entities': {},
            'original_message': message
        }

    def _extract_entities(self, intent: str, message: str) -> Dict[str, Any]:
        """Extract relevant entities from message based on intent."""
        entities = {}

        if intent == 'SET_PREFERENCES':
            # Extract product name and preference type
            # "I don't like eggs" → product: "eggs", type: "dislike"
            # "prefer oatly" → product: "oatly", type: "prefer"
            # "avoid nitrates" → ingredient: "nitrates", type: "avoid"

            if re.search(r'\b(?:don\'?t\s+like|hate|dislike)\s+(\w+)', message):
                match = re.search(r'\b(?:don\'?t\s+like|hate|dislike)\s+(\w+)', message)
                entities['product'] = match.group(1)
                entities['type'] = 'dislike'

            elif re.search(r'\bprefer\s+(\w+)', message):
                match = re.search(r'\bprefer\s+(\w+)', message)
                entities['product'] = match.group(1)
                entities['type'] = 'prefer'

            elif re.search(r'\bavoid\s+(\w+)', message):
                match = re.search(r'\bavoid\s+(\w+)', message)
                entities['ingredient'] = match.group(1)
                entities['type'] = 'avoid'

        elif intent == 'MANAGE_STAPLES':
            # Extract product name if making something a staple
            if re.search(r'\bmake\s+([\w\s]+?)\s+a\s+staple', message):
                match = re.search(r'\bmake\s+([\w\s]+?)\s+a\s+staple', message)
                entities['product'] = match.group(1).strip()
                entities['action'] = 'add'

            elif re.search(r'\badd\s+([\w\s]+?)\s+(?:as\s+)?(?:a\s+)?staple', message):
                match = re.search(r'\badd\s+([\w\s]+?)\s+(?:as\s+)?(?:a\s+)?staple', message)
                entities['product'] = match.group(1).strip()
                entities['action'] = 'add'

        return entities

    def _normalize_for_cache(self, message: str) -> str:
        """
        Normalize message for cache key generation.
        Handles minor variations in spacing, punctuation, and case.
        """
        # Convert to lowercase
        normalized = message.lower()

        # Remove extra whitespace
        normalized = ' '.join(normalized.split())

        # Remove trailing punctuation
        normalized = normalized.rstrip('!?.,;:')

        # Create hash for consistent key length
        return hashlib.md5(normalized.encode()).hexdigest()

    def _get_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get result from cache if not expired."""
        if cache_key not in self._intent_cache:
            return None

        result, timestamp = self._intent_cache[cache_key]

        # Check if expired
        if datetime.now() - timestamp > self.cache_ttl:
            del self._intent_cache[cache_key]
            logger.debug(f"Cache entry expired and removed")
            return None

        return result

    def _add_to_cache(self, cache_key: str, result: Dict[str, Any]):
        """Add result to cache with timestamp."""
        # If cache is full, remove oldest entry
        if len(self._intent_cache) >= self.max_cache_size:
            oldest_key = min(self._intent_cache.keys(),
                           key=lambda k: self._intent_cache[k][1])
            del self._intent_cache[oldest_key]
            logger.debug(f"Cache full, removed oldest entry")

        self._intent_cache[cache_key] = (result, datetime.now())

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        total_requests = self._cache_hits + self._cache_misses
        hit_rate = (self._cache_hits / total_requests * 100) if total_requests > 0 else 0

        return {
            'cache_size': len(self._intent_cache),
            'max_cache_size': self.max_cache_size,
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'total_requests': total_requests,
            'hit_rate_percent': round(hit_rate, 1)
        }

    def clear_cache(self):
        """Clear all cached results."""
        self._intent_cache.clear()
        logger.info("Intent cache cleared")

    def is_command(self, message: str) -> bool:
        """Check if message is a command (starts with /)."""
        return message.strip().startswith('/')

    def suggest_alternatives(self, message: str) -> Optional[str]:
        """Suggest how to rephrase if intent not detected."""
        message_lower = message.lower()

        # Check for shopping-related keywords
        if any(word in message_lower for word in ['shop', 'buy', 'order', 'groceries', 'food']):
            return "Did you mean: \"Let's go shopping\" or \"I need to order groceries\"?"

        # Check for budget-related keywords
        if any(word in message_lower for word in ['budget', 'spending', 'cost', 'price', 'money']):
            return "Did you mean: \"Show me the budget\" or \"How much am I spending\"?"

        # Check for staples-related keywords
        if any(word in message_lower for word in ['staple', 'need', 'regular', 'always']):
            return "Did you mean: \"What staples do we need\" or \"Manage staples\"?"

        return None
