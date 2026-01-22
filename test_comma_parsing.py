#!/usr/bin/env python3
"""Test comma-separated item parsing."""

def parse_items(message_text):
    """Parse comma-separated items from user message."""
    raw_items = [item.strip() for item in message_text.split(',')]
    new_items = [item for item in raw_items if item]
    return new_items

# Test cases
test_cases = [
    ("bread", ["bread"]),
    ("bread, milk", ["bread", "milk"]),
    ("bread, milk, eggs", ["bread", "milk", "eggs"]),
    ("  bread  ,  milk  ", ["bread", "milk"]),
    ("sourdough bread, oat milk, cherry tomatoes",
     ["sourdough bread", "oat milk", "cherry tomatoes"]),
    ("eggs,cheese,butter", ["eggs", "cheese", "butter"]),  # No spaces
]

print("Testing comma-separated item parsing:\n")

all_passed = True
for input_text, expected in test_cases:
    result = parse_items(input_text)
    passed = result == expected
    all_passed = all_passed and passed

    status = "✓" if passed else "✗"
    print(f"{status} Input: '{input_text}'")
    print(f"  Expected: {expected}")
    print(f"  Got:      {result}")
    if not passed:
        print("  FAILED!")
    print()

if all_passed:
    print("All tests passed! ✓")
else:
    print("Some tests failed! ✗")
