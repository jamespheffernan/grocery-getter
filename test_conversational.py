#!/usr/bin/env python3
"""
Test Conversational Interface - Natural Language Understanding
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.services.intent_detector import IntentDetector

print("\n" + "="*70)
print("CONVERSATIONAL INTERFACE TEST")
print("="*70 + "\n")

detector = IntentDetector()

# Test cases with expected intents
test_cases = [
    # Shopping intents
    ("Let's go shopping", "START_SHOPPING"),
    ("I need to buy groceries", "START_SHOPPING"),
    ("Time to order food", "START_SHOPPING"),
    ("Can we get groceries today?", "START_SHOPPING"),
    ("Want to shop for the week", "START_SHOPPING"),

    # Budget intents
    ("Show me the budget", "VIEW_BUDGET"),
    ("How much am I spending?", "VIEW_BUDGET"),
    ("What's our weekly spend", "VIEW_BUDGET"),
    ("Budget status", "VIEW_BUDGET"),
    ("Spending insights", "VIEW_BUDGET"),

    # Staples intents
    ("What staples do we need?", "MANAGE_STAPLES"),
    ("Show me the staples", "MANAGE_STAPLES"),
    ("Manage staples", "MANAGE_STAPLES"),
    ("Check staples status", "MANAGE_STAPLES"),
    ("What staples are due", "MANAGE_STAPLES"),
    ("Make oat milk a staple", "MANAGE_STAPLES"),

    # Status intents
    ("Show me the status", "VIEW_STATUS"),
    ("What's configured?", "VIEW_STATUS"),
    ("Current settings", "VIEW_STATUS"),

    # Preferences intents
    ("I don't like eggs", "SET_PREFERENCES"),
    ("Prefer organic milk", "SET_PREFERENCES"),
    ("Avoid nitrates", "SET_PREFERENCES"),
    ("I hate pork", "SET_PREFERENCES"),

    # Help intents
    ("Help", "HELP"),
    ("What can you do?", "HELP"),
    ("How does this work", "HELP"),

    # Greetings
    ("Hi", "GREETING"),
    ("Hello", "GREETING"),
    ("Hey there", "GREETING"),
    ("Good morning", "GREETING"),

    # Unrecognized
    ("The weather is nice today", None),
    ("Random sentence", None),
]

print("Testing intent detection...\n")
print("-" * 70)

passed = 0
failed = 0

for message, expected_intent in test_cases:
    result = detector.detect_intent(message)
    detected_intent = result['intent']
    entities = result['entities']

    # Check if detection matches expected
    if detected_intent == expected_intent:
        status = "✅ PASS"
        passed += 1
    else:
        status = "❌ FAIL"
        failed += 1

    print(f"\n{status}")
    print(f"  Input: \"{message}\"")
    print(f"  Expected: {expected_intent}")
    print(f"  Detected: {detected_intent}")

    if entities:
        print(f"  Entities: {entities}")

print("\n" + "="*70)
print("RESULTS")
print("="*70 + "\n")

print(f"✅ Passed: {passed}/{len(test_cases)}")
print(f"❌ Failed: {failed}/{len(test_cases)}")
print(f"Success rate: {(passed/len(test_cases)*100):.1f}%")

if failed == 0:
    print("\n🎉 ALL TESTS PASSED!")
else:
    print(f"\n⚠️  {failed} tests failed")

# Demonstrate conversational flow
print("\n" + "="*70)
print("EXAMPLE CONVERSATIONAL FLOWS")
print("="*70 + "\n")

flows = [
    {
        'name': 'Shopping Flow',
        'messages': [
            "Hi",
            "Let's go shopping",
            "oat milk",
            "eggs",
            "/done"
        ]
    },
    {
        'name': 'Budget Check',
        'messages': [
            "How much am I spending this month?",
            "Show me the trends"
        ]
    },
    {
        'name': 'Staples Management',
        'messages': [
            "What staples do we need?",
            "Make oat milk a staple"
        ]
    },
    {
        'name': 'Setting Preferences',
        'messages': [
            "I don't like ham",
            "Prefer organic eggs",
            "Avoid nitrates in bacon"
        ]
    }
]

for flow in flows:
    print(f"**{flow['name']}**\n")

    for message in flow['messages']:
        result = detector.detect_intent(message)
        intent = result['intent']

        if detector.is_command(message):
            print(f"  User: {message} (command)")
        elif intent:
            print(f"  User: \"{message}\" → Detected: {intent}")
        else:
            print(f"  User: \"{message}\" → No intent detected")

    print()

# Show natural language examples
print("="*70)
print("NATURAL LANGUAGE EXAMPLES")
print("="*70 + "\n")

examples = {
    "Shopping": [
        "Let's go shopping",
        "I need to buy groceries",
        "Time to order some food",
        "Can we shop today?",
        "Want to get groceries",
    ],
    "Budget": [
        "Show me the budget",
        "How much are we spending?",
        "What's our weekly spend?",
        "Budget insights please",
    ],
    "Staples": [
        "What staples do we need?",
        "Check staples status",
        "Show me staples list",
        "What staples are due?",
    ],
    "Preferences": [
        "I don't like eggs",
        "Prefer organic milk",
        "Avoid nitrates",
        "I hate blue cheese",
    ],
}

for category, phrases in examples.items():
    print(f"**{category}:**")
    for phrase in phrases:
        print(f"  • \"{phrase}\"")
    print()

print("="*70)
print("BENEFITS")
print("="*70 + "\n")

print("""
✅ **Natural Conversation:** Just chat normally
✅ **No Commands Needed:** Say what you mean
✅ **Multiple Phrasings:** Many ways to express same intent
✅ **Entity Extraction:** Understands context
✅ **Helpful Suggestions:** Guides you if unclear
✅ **Commands Still Work:** /shop works too

**Before (Command-Only):**
User: /shop
User: /budget
User: /managestaples

**After (Conversational):**
User: "Let's go shopping"
User: "How much am I spending?"
User: "What staples do we need?"

Much more natural! 🎉
""")

print("="*70 + "\n")
