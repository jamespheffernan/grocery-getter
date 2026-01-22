"""
Pydantic models for data validation and structure.

Simplified for Claude-native memory - Claude decides status based on patterns,
not mechanical state transitions.
"""

from datetime import datetime
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field


class Product(BaseModel):
    """
    Simplified product model for Claude-native memory.

    Claude decides product status based on purchase patterns and conversation,
    not rigid state machine transitions.
    """

    name: str
    status: Literal["unknown", "trying", "liked", "staple", "disliked"] = "unknown"
    brand: Optional[str] = None
    last_purchased: Optional[datetime] = None
    typical_price: Optional[float] = None
    purchase_count: int = 0

    # Natural language notes - Claude writes freely here
    # e.g., "Household Member B prefers this without nitrates", "Good for weeknight dinners"
    notes: Optional[str] = None

    # Substitutes Claude has learned are acceptable
    acceptable_substitutes: List[str] = Field(default_factory=list)


class OrderItem(BaseModel):
    """Individual item in an order."""

    product_name: str
    quantity: int = 1
    price: float
    product_id: Optional[str] = None  # Store-specific product ID
    requires_approval: bool = False
    approval_reason: Optional[str] = None


class Order(BaseModel):
    """Order model."""

    order_id: Optional[str] = None
    date: datetime = Field(default_factory=datetime.now)
    store: str
    items: List[OrderItem]
    total: float
    delivery_slot: Optional[str] = None
    status: Literal["pending", "approved", "placed", "delivered", "cancelled"] = "pending"


class User(BaseModel):
    """User model."""

    user_id: str  # "household-member-a" or "household-member-b"
    telegram_id: Optional[int] = None
    telegram_username: Optional[str] = None
    dietary: List[str] = Field(default_factory=list)
    dislikes: List[str] = Field(default_factory=list)
    cooking_style: Optional[str] = None
    product_preferences: Dict[str, Any] = Field(default_factory=dict)


class Staple(BaseModel):
    """Staple item configuration."""

    name: str
    brand: Optional[str] = None
    reorder_after_weeks: int = 1


class BudgetConfig(BaseModel):
    """Budget configuration."""

    typical_weekly_spend: float = 90.0
    notify_at: float = 0.10  # 10% variance
    confirm_at: float = 0.25  # 25% variance
    review_at: float = 0.50  # 50% variance


class Memory(BaseModel):
    """
    A single memory/preference that Claude has learned through conversation.

    These are natural language notes that Claude writes and references.
    Categories help organize but Claude writes freely.
    """

    content: str  # The actual memory, e.g., "Household Member B avoids nitrates in ham"
    category: Literal["dietary", "preference", "shopping", "cooking", "general"] = "general"
    created_at: datetime = Field(default_factory=datetime.now)
    source: Optional[str] = None  # How Claude learned this, e.g., "conversation on 2026-01-09"
