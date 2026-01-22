#!/usr/bin/env python3
"""
Migrate preferences.md to the new simplified schema.

Old schema had many unused fields:
- context, price_sensitivity, shopping_method, substitution_rules,
  household_consensus, user_preferences, detailed_preferences

New schema is simpler:
- name, status, brand, last_purchased, typical_price, purchase_count, notes, acceptable_substitutes

This script:
1. Reads the old format
2. Converts to new format
3. Migrates detailed_preferences.must_avoid to notes
4. Maps old status names to new ones (trial -> trying, approved -> liked)
"""

import yaml
from pathlib import Path
from datetime import datetime


def migrate_product(name: str, old_data: dict) -> dict:
    """Convert a product from old schema to new schema."""

    # Map old status to new status
    status_map = {
        "unknown": "unknown",
        "trial": "trying",
        "approved": "liked",
        "staple": "staple",
        "disliked": "disliked"
    }

    old_status = old_data.get("status", "unknown")
    new_status = status_map.get(old_status, old_status)

    # Build notes from detailed_preferences
    notes = None
    detailed_prefs = old_data.get("detailed_preferences", {})
    if detailed_prefs:
        notes_parts = []
        if detailed_prefs.get("must_avoid"):
            notes_parts.append(f"Avoid: {', '.join(detailed_prefs['must_avoid'])}")
        if detailed_prefs.get("must_have"):
            notes_parts.append(f"Must have: {', '.join(detailed_prefs['must_have'])}")
        if detailed_prefs.get("notes"):
            notes_parts.append(detailed_prefs["notes"])
        if notes_parts:
            notes = ". ".join(notes_parts)

    # Get acceptable substitutes from old substitution_rules
    acceptable_substitutes = []
    if old_data.get("substitution_rules", {}).get("acceptable"):
        acceptable_substitutes = old_data["substitution_rules"]["acceptable"]

    # Build new product
    new_product = {
        "name": name,
        "status": new_status,
    }

    # Only include fields that have values
    if old_data.get("brand"):
        new_product["brand"] = old_data["brand"]

    if old_data.get("last_purchased"):
        new_product["last_purchased"] = old_data["last_purchased"]

    if old_data.get("typical_price"):
        new_product["typical_price"] = old_data["typical_price"]

    if old_data.get("purchase_count", 0) > 0:
        new_product["purchase_count"] = old_data["purchase_count"]

    if notes:
        new_product["notes"] = notes

    if acceptable_substitutes:
        new_product["acceptable_substitutes"] = acceptable_substitutes

    return new_product


def migrate_preferences():
    """Migrate preferences.md to new schema."""
    prefs_file = Path(".claude/preferences.md")

    if not prefs_file.exists():
        print("No preferences.md found")
        return

    # Read current content
    with open(prefs_file, 'r') as f:
        content = f.read()

    # Extract YAML
    yaml_blocks = []
    in_yaml = False
    current_block = []

    for line in content.split('\n'):
        if line.strip().startswith('```yaml'):
            in_yaml = True
            current_block = []
        elif line.strip().startswith('```') and in_yaml:
            in_yaml = False
            if current_block:
                yaml_blocks.append('\n'.join(current_block))
        elif in_yaml:
            current_block.append(line)

    if not yaml_blocks:
        print("No YAML found in preferences.md")
        return

    # Parse YAML
    data = yaml.safe_load(yaml_blocks[0]) or {}
    old_products = data.get("products", {})

    print(f"Found {len(old_products)} products to migrate")

    # Migrate each product
    new_products = {}
    for name, old_data in old_products.items():
        new_product = migrate_product(name, old_data)
        new_products[name] = new_product

        # Show changes
        if new_product.get("notes"):
            print(f"  + {name}: Added notes: {new_product['notes']}")

    # Write new format
    new_data = {"products": new_products}

    # Preserve markdown header
    header = """# Product Preferences

This file tracks product states and preferences learned over time.

## Product States

Products have simple states based on Claude's judgment:
- **unknown**: Never bought before
- **trying**: Bought once or twice, still evaluating
- **liked**: User likes it, will buy again
- **staple**: Regular purchase, always have on hand
- **disliked**: Don't buy again

## Products

"""

    yaml_str = yaml.dump(new_data, default_flow_style=False, sort_keys=False, allow_unicode=True)

    # Backup old file
    backup_file = Path(".claude/preferences.md.backup")
    with open(backup_file, 'w') as f:
        f.write(content)
    print(f"Backed up old file to {backup_file}")

    # Write new file
    with open(prefs_file, 'w') as f:
        f.write(header)
        f.write('```yaml\n')
        f.write(yaml_str)
        f.write('```\n')

    print(f"Migrated {len(new_products)} products to new schema")
    print("Done!")


if __name__ == "__main__":
    migrate_preferences()
