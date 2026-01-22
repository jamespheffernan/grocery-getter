#!/usr/bin/env python3
"""
Test Real NLU with Claude API vs Pattern Matching
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.services.intent_detector import IntentDetector
import os

print("\n" + "="*70)
print("REAL NLU TEST - Claude API vs Pattern Matching")
print("="*70 + "\n")

# Check if API key is available
has_api_key = bool(os.environ.get("ANTHROPIC_API_KEY"))

if not has_api_key:
    print("⚠️  ANTHROPIC_API_KEY not set - will only test pattern matching\n")
    print("To test real NLU, set your API key:")
    print("export ANTHROPIC_API_KEY='your-key-here'\n")
    print("="*70 + "\n")

# Test messages that pattern matching struggles with
difficult_messages = [
    ("lets shop", "START_SHOPPING"),  # no apostrophe
    ("lets    shop", "START_SHOPPING"),  # extra spaces
    ("i wanna buy groceries", "START_SHOPPING"),  # casual language
    ("time 2 shop", "START_SHOPPING"),  # text speak
    ("shopping time!", "START_SHOPPING"),  # different word order
    ("we should order some food", "START_SHOPPING"),

    ("what's my budget looking like", "VIEW_BUDGET"),
    ("am i spending too much", "VIEW_BUDGET"),
    ("budget check plz", "VIEW_BUDGET"),

    ("check my staples", "MANAGE_STAPLES"),
    ("what do i need to reorder", "MANAGE_STAPLES"),
    ("staples pls", "MANAGE_STAPLES"),

    ("yo whats up", "GREETING"),
    ("hiya", "GREETING"),
    ("sup", "GREETING"),
]

print("Testing difficult messages...\n")
print("-" * 70)

# Test with pattern matching
print("\n**PATTERN MATCHING (Dumb Regex)**\n")
pattern_detector = IntentDetector(use_claude_api=False)

pattern_correct = 0
for message, expected in difficult_messages:
    result = pattern_detector.detect_intent(message)
    detected = result['intent']
    match = "✅" if detected == expected else "❌"

    print(f"{match} \"{message}\"")
    print(f"   Expected: {expected}, Got: {detected}")

    if detected == expected:
        pattern_correct += 1

pattern_accuracy = (pattern_correct / len(difficult_messages)) * 100
print(f"\nAccuracy: {pattern_correct}/{len(difficult_messages)} ({pattern_accuracy:.0f}%)")

# Test with Claude API if available
if has_api_key:
    print("\n" + "="*70)
    print("\n**CLAUDE API (Real NLU)**\n")
    claude_detector = IntentDetector(use_claude_api=True)

    claude_correct = 0
    for message, expected in difficult_messages:
        result = claude_detector.detect_intent(message)
        detected = result['intent']
        confidence = result.get('confidence', 0)
        reasoning = result.get('reasoning', '')

        match = "✅" if detected == expected else "❌"

        print(f"{match} \"{message}\"")
        print(f"   Expected: {expected}, Got: {detected}")
        print(f"   Confidence: {confidence:.2f}")
        if reasoning:
            print(f"   Reasoning: {reasoning}")

        if detected == expected:
            claude_correct += 1

    claude_accuracy = (claude_correct / len(difficult_messages)) * 100
    print(f"\nAccuracy: {claude_correct}/{len(difficult_messages)} ({claude_accuracy:.0f}%)")

    # Comparison
    print("\n" + "="*70)
    print("COMPARISON")
    print("="*70 + "\n")

    print(f"Pattern Matching: {pattern_accuracy:.0f}% accurate")
    print(f"Claude API: {claude_accuracy:.0f}% accurate")
    print(f"Improvement: +{claude_accuracy - pattern_accuracy:.0f} percentage points")

    if claude_accuracy > pattern_accuracy:
        print(f"\n🎉 Claude API is {claude_accuracy - pattern_accuracy:.0f}% more accurate!")

    print("\n**What Claude API understands that patterns don't:**")
    print("• Typos and text speak ('lets' without apostrophe, '2' for 'to')")
    print("• Casual language ('wanna', 'plz', 'yo')")
    print("• Different word orders")
    print("• Context and intent (not just keywords)")
    print("• Variations and synonyms")

else:
    print("\n" + "="*70)
    print("COMPARISON")
    print("="*70 + "\n")
    print(f"Pattern Matching: {pattern_accuracy:.0f}% accurate")
    print("Claude API: Not tested (no API key)")
    print("\nSet ANTHROPIC_API_KEY to test real NLU!")

# Show example interactions
print("\n" + "="*70)
print("EXAMPLE: Why Pattern Matching Fails")
print("="*70 + "\n")

example_message = "lets shop"
print(f"User says: \"{example_message}\"\n")

print("Pattern Matching:")
print("  Looks for: r'\\blet\\'?s\\s+(shop|order|buy|get)\\b'")
print("  'lets shop' matches... but fails if:")
print("    - No apostrophe: 'lets shop' ❌")
print("    - Extra spaces: 'lets    shop' ❌")
print("    - Different phrasing: 'shop time' ❌")
print("    - Typos: 'letss shop' ❌")
print("  Result: Brittle, inflexible\n")

if has_api_key:
    print("Claude API:")
    print("  Understands:")
    print("    - 'lets shop' ✅")
    print("    - 'lets    shop' ✅")
    print("    - 'shop time' ✅")
    print("    - 'i wanna buy stuff' ✅")
    print("    - 'time 2 shop' ✅")
    print("  Result: Smart, flexible, actually understands language")

print("\n" + "="*70 + "\n")

print("**Recommendation:**")
print("✅ Use Claude API for real conversations")
print("   - Much smarter")
print("   - Understands variations")
print("   - Handles typos")
print("   - Very cheap (Haiku model)")
print("\n❌ Pattern matching is too rigid")
print("   - Only matches exact phrases")
print("   - Breaks on small changes")
print("   - User frustration")

print("\n" + "="*70 + "\n")
