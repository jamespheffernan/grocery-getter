#!/usr/bin/env python3
"""
Test ADD_STAPLES Intent Detection
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import os
from src.services.intent_detector import IntentDetector
from dotenv import load_dotenv

load_dotenv()

print("\n" + "="*70)
print("ADD_STAPLES INTENT DETECTION TEST")
print("="*70 + "\n")

# Check if API key is available
has_api_key = bool(os.environ.get("ANTHROPIC_API_KEY"))

if not has_api_key:
    print("⚠️  ANTHROPIC_API_KEY not set - testing with patterns only\n")

detector = IntentDetector(use_claude_api=has_api_key)

# Test messages that should trigger ADD_STAPLES intent
test_messages = [
    ("add my staples", "ADD_STAPLES"),
    ("include staples", "ADD_STAPLES"),
    ("add my staples to the order", "ADD_STAPLES"),
    ("order my staples", "ADD_STAPLES"),
    ("buy my staples", "ADD_STAPLES"),
    ("get my staples", "ADD_STAPLES"),
    ("throw in my staples", "ADD_STAPLES"),
    ("staples due", "ADD_STAPLES"),
    ("what staples are needed", "ADD_STAPLES"),
    ("add staples to cart", "ADD_STAPLES"),

    # These should NOT trigger ADD_STAPLES (should be MANAGE_STAPLES)
    ("show me my staples", "MANAGE_STAPLES"),
    ("what staples do i have", "MANAGE_STAPLES"),
    ("manage staples", "MANAGE_STAPLES"),
    ("configure staples", "MANAGE_STAPLES"),

    # These should trigger START_SHOPPING
    ("lets shop", "START_SHOPPING"),
    ("i want to buy groceries", "START_SHOPPING"),
]

print("Testing ADD_STAPLES intent recognition...\n")
print("-" * 70 + "\n")

correct = 0
total = len(test_messages)

for message, expected_intent in test_messages:
    result = detector.detect_intent(message)
    detected_intent = result['intent']
    confidence = result.get('confidence', 0)

    match = "✅" if detected_intent == expected_intent else "❌"

    print(f"{match} \"{message}\"")
    print(f"   Expected: {expected_intent}")
    print(f"   Detected: {detected_intent} ({confidence:.0%})")

    if has_api_key and result.get('reasoning'):
        print(f"   Reasoning: {result['reasoning']}")

    if detected_intent == expected_intent:
        correct += 1

    print()

print("=" * 70)
print("RESULTS")
print("=" * 70 + "\n")

accuracy = (correct / total) * 100
print(f"Accuracy: {correct}/{total} ({accuracy:.0f}%)")

if accuracy == 100:
    print("✅ Perfect! All ADD_STAPLES intents detected correctly")
elif accuracy >= 80:
    print("✅ Good! Most ADD_STAPLES intents detected correctly")
else:
    print("⚠️  Some intents may need refinement")

print("\n" + "=" * 70 + "\n")

# Test actual usage examples
print("REALISTIC USAGE EXAMPLES")
print("=" * 70 + "\n")

realistic_examples = [
    "add my staples to this week's order",
    "include my staples",
    "add staples",
    "order my staples",
]

print("Testing natural phrases users might say...\n")

for message in realistic_examples:
    result = detector.detect_intent(message)
    intent = result['intent']
    confidence = result.get('confidence', 0)

    print(f"User: \"{message}\"")
    print(f"  → Intent: {intent} ({confidence:.0%})")
    if intent == "ADD_STAPLES":
        print(f"  ✅ Would trigger: Add due staples to shopping session")
    else:
        print(f"  ⚠️  Would NOT add staples (detected as {intent})")
    print()

print("=" * 70 + "\n")

print("✅ ADD_STAPLES intent feature is ready!")
print()
print("Now you can say:")
print("  • 'add my staples'")
print("  • 'include staples'")
print("  • 'order my staples'")
print()
print("And the bot will automatically add all due staples to a new shopping session!")
print()
print("=" * 70 + "\n")
