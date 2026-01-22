"""
CLAUDE.md memory manager for reading and writing YAML-based memory files.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import threading

from src.memory.schemas import Product, Order, User, Staple, Memory


class ClaudeMDManager:
    """Manages CLAUDE.md hierarchical memory files."""

    def __init__(self, claude_dir: str = ".claude"):
        self.claude_dir = Path(claude_dir)
        self.lock = threading.Lock()  # Thread-safe file operations

        # Ensure directory structure exists
        self._ensure_structure()

    def _ensure_structure(self):
        """Ensure all required directories and files exist."""
        self.claude_dir.mkdir(exist_ok=True)
        (self.claude_dir / "users").mkdir(exist_ok=True)

        # Create empty files if they don't exist
        for filename in ["CLAUDE.md", "preferences.md", "household.md", "history.md"]:
            filepath = self.claude_dir / filename
            if not filepath.exists():
                filepath.touch()

    def _read_yaml_section(self, filepath: Path, section_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Read YAML section from a markdown file.

        Args:
            filepath: Path to the markdown file
            section_name: Optional section name to extract (e.g., "products")

        Returns:
            Dict containing the YAML data
        """
        if not filepath.exists():
            return {}

        with open(filepath, 'r') as f:
            content = f.read()

        # Extract YAML from code blocks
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

        # Parse YAML
        if yaml_blocks:
            data = yaml.safe_load(yaml_blocks[0]) or {}
            if section_name and section_name in data:
                return data[section_name]
            return data

        return {}

    def _write_yaml_section(self, filepath: Path, data: Dict[str, Any], preserve_comments: bool = True):
        """
        Write YAML section to a markdown file, preserving markdown structure.

        Args:
            filepath: Path to the markdown file
            data: Dictionary to write as YAML
            preserve_comments: Whether to preserve non-YAML content
        """
        with self.lock:
            # Read existing content
            existing_content = ""
            yaml_start = -1
            yaml_end = -1

            if filepath.exists() and preserve_comments:
                with open(filepath, 'r') as f:
                    lines = f.readlines()

                # Find YAML block boundaries
                in_yaml = False
                for i, line in enumerate(lines):
                    if line.strip().startswith('```yaml'):
                        yaml_start = i
                        in_yaml = True
                    elif line.strip().startswith('```') and in_yaml:
                        yaml_end = i
                        break

                # Preserve content before YAML
                if yaml_start > 0:
                    existing_content = ''.join(lines[:yaml_start])

            # Write new content
            yaml_str = yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True)

            with open(filepath, 'w') as f:
                if existing_content:
                    f.write(existing_content)
                f.write('```yaml\n')
                f.write(yaml_str)
                f.write('```\n')

    # === Preferences ===

    def get_product(self, product_name: str) -> Optional[Product]:
        """Get a product from preferences."""
        products = self._read_yaml_section(self.claude_dir / "preferences.md", "products")
        if product_name in products:
            return Product(**products[product_name])
        return None

    def save_product(self, product: Product):
        """Save a product to preferences."""
        products = self._read_yaml_section(self.claude_dir / "preferences.md", "products")
        products[product.name] = product.model_dump(exclude_none=True)

        full_data = self._read_yaml_section(self.claude_dir / "preferences.md")
        full_data["products"] = products
        self._write_yaml_section(self.claude_dir / "preferences.md", full_data)

    def get_all_products(self) -> Dict[str, Product]:
        """Get all products from preferences."""
        products_data = self._read_yaml_section(self.claude_dir / "preferences.md", "products")
        return {name: Product(**data) for name, data in products_data.items()}

    # === Household ===

    def get_household_config(self) -> Dict[str, Any]:
        """Get household configuration."""
        return self._read_yaml_section(self.claude_dir / "household.md")

    def save_household_config(self, config: Dict[str, Any]):
        """Save household configuration."""
        self._write_yaml_section(self.claude_dir / "household.md", config)

    def get_staples(self) -> List[Staple]:
        """Get staple items list."""
        household = self.get_household_config()
        staples_data = household.get("staples", {}).get("always_have", [])
        return [Staple(**item) for item in staples_data]

    def get_budget_config(self) -> Dict[str, Any]:
        """Get budget configuration."""
        household = self.get_household_config()
        return household.get("budget", {})

    # === History ===

    def add_order(self, order: Order):
        """Add an order to history."""
        history = self._read_yaml_section(self.claude_dir / "history.md")

        if "order_history" not in history:
            history["order_history"] = []

        order_data = order.model_dump(exclude_none=True)
        # Convert datetime to string for YAML
        order_data["date"] = order.date.isoformat()

        history["order_history"].append(order_data)
        self._write_yaml_section(self.claude_dir / "history.md", history)

    def get_order_history(self, limit: Optional[int] = None) -> List[Order]:
        """Get order history, optionally limited to recent N orders."""
        history = self._read_yaml_section(self.claude_dir / "history.md")
        orders_data = history.get("order_history", [])

        if limit:
            orders_data = orders_data[-limit:]

        orders = []
        for order_data in orders_data:
            # Convert ISO string back to datetime
            if "date" in order_data and isinstance(order_data["date"], str):
                order_data["date"] = datetime.fromisoformat(order_data["date"])
            orders.append(Order(**order_data))

        return orders

    # === Users ===

    def get_user(self, user_id: str) -> Optional[User]:
        """Get user preferences."""
        user_file = self.claude_dir / "users" / f"{user_id}.md"
        if not user_file.exists():
            return None

        user_data = self._read_yaml_section(user_file)
        return User(**user_data)

    def save_user(self, user: User):
        """Save user preferences."""
        user_file = self.claude_dir / "users" / f"{user.user_id}.md"

        # Preserve markdown header
        header = f"# {user.user_id.title()}'s Preferences\n\nIndividual preferences for {user.user_id.title()}.\n\n"

        user_data = user.model_dump(exclude_none=True)

        with self.lock:
            with open(user_file, 'w') as f:
                f.write(header)
                f.write('```yaml\n')
                f.write(yaml.dump(user_data, default_flow_style=False, sort_keys=False))
                f.write('```\n')

    def get_all_users(self) -> Dict[str, User]:
        """Get all users."""
        users = {}
        users_dir = self.claude_dir / "users"

        for user_file in users_dir.glob("*.md"):
            user_id = user_file.stem
            user = self.get_user(user_id)
            if user:
                users[user_id] = user

        return users

    # === Memories (Claude-native learning) ===

    def add_memory(self, memory: Memory):
        """
        Add a memory that Claude has learned through conversation.

        Args:
            memory: Memory object with content, category, etc.
        """
        history = self._read_yaml_section(self.claude_dir / "history.md")

        if "memories" not in history:
            history["memories"] = []

        memory_data = memory.model_dump(exclude_none=True)
        memory_data["created_at"] = memory.created_at.isoformat()

        history["memories"].append(memory_data)
        self._write_yaml_section(self.claude_dir / "history.md", history)

    def get_memories(self, category: Optional[str] = None) -> List[Memory]:
        """
        Get all memories, optionally filtered by category.

        Args:
            category: Optional category filter (dietary, preference, shopping, cooking, general)

        Returns:
            List of Memory objects
        """
        history = self._read_yaml_section(self.claude_dir / "history.md")
        memories_data = history.get("memories", [])

        memories = []
        for mem_data in memories_data:
            if "created_at" in mem_data and isinstance(mem_data["created_at"], str):
                mem_data["created_at"] = datetime.fromisoformat(mem_data["created_at"])
            memory = Memory(**mem_data)
            if category is None or memory.category == category:
                memories.append(memory)

        return memories

    def search_memories(self, query: str) -> List[Memory]:
        """
        Search memories for relevant content.

        Args:
            query: Search term (case-insensitive)

        Returns:
            List of matching Memory objects
        """
        all_memories = self.get_memories()
        query_lower = query.lower()

        return [m for m in all_memories if query_lower in m.content.lower()]

    # === Product Updates (Claude-native) ===

    def update_product_status(self, product_name: str, status: str, notes: Optional[str] = None) -> bool:
        """
        Update a product's status and optionally add notes.

        Claude uses this to mark products as liked/disliked/staple based on
        conversation context, not mechanical state transitions.

        Args:
            product_name: Name of the product to update
            status: New status (unknown, trying, liked, staple, disliked)
            notes: Optional notes to add/update

        Returns:
            True if product was found and updated, False otherwise
        """
        products = self._read_yaml_section(self.claude_dir / "preferences.md", "products")

        # Find matching product (case-insensitive partial match)
        matched_key = None
        for key in products:
            if product_name.lower() in key.lower() or key.lower() in product_name.lower():
                matched_key = key
                break

        if not matched_key:
            return False

        products[matched_key]["status"] = status
        if notes:
            products[matched_key]["notes"] = notes

        full_data = self._read_yaml_section(self.claude_dir / "preferences.md")
        full_data["products"] = products
        self._write_yaml_section(self.claude_dir / "preferences.md", full_data)
        return True

    def add_product_note(self, product_name: str, note: str) -> bool:
        """
        Add or update notes on a product.

        Args:
            product_name: Name of the product
            note: Note to add (replaces existing notes)

        Returns:
            True if product was found and updated, False otherwise
        """
        products = self._read_yaml_section(self.claude_dir / "preferences.md", "products")

        # Find matching product
        matched_key = None
        for key in products:
            if product_name.lower() in key.lower() or key.lower() in product_name.lower():
                matched_key = key
                break

        if not matched_key:
            return False

        products[matched_key]["notes"] = note

        full_data = self._read_yaml_section(self.claude_dir / "preferences.md")
        full_data["products"] = products
        self._write_yaml_section(self.claude_dir / "preferences.md", full_data)
        return True

    def get_key_preferences_summary(self) -> Dict[str, Any]:
        """
        Get a summary of key preferences for the system prompt.

        Returns dict with:
        - staples: List of staple product names
        - recent_memories: Last 5 memories Claude has noted
        - disliked: Products marked as disliked
        - key_notes: Products with notes (preferences)
        """
        # Get staple products
        products = self.get_all_products()
        staples = [p.name for p in products.values() if p.status == "staple"]
        disliked = [p.name for p in products.values() if p.status == "disliked"]

        # Products with notes (important preferences)
        key_notes = {p.name: p.notes for p in products.values() if p.notes}

        # Recent memories
        memories = self.get_memories()
        recent_memories = sorted(memories, key=lambda m: m.created_at, reverse=True)[:5]

        return {
            "staples": staples[:10],  # Top 10 staples
            "disliked": disliked,
            "key_notes": key_notes,
            "recent_memories": [m.content for m in recent_memories]
        }
