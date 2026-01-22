"""
Configuration management for the Grocery Shopper Agent.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Config:
    """Configuration class for accessing environment variables."""

    def __init__(self):
        # Load .env file from project root
        env_path = Path(__file__).parent.parent.parent / ".env"
        load_dotenv(dotenv_path=env_path)

    @property
    def telegram_token(self) -> str:
        """Telegram Bot API token."""
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN not set in environment")
        return token

    @property
    def telegram_chat_id(self) -> Optional[int]:
        """Telegram group chat ID (optional, can be auto-detected)."""
        chat_id = os.getenv("TELEGRAM_CHAT_ID")
        return int(chat_id) if chat_id else None

    @property
    def tesco_api_key(self) -> Optional[str]:
        """Tesco API key for product search."""
        return os.getenv("TESCO_API_KEY")

    @property
    def claude_dir(self) -> str:
        """Path to CLAUDE.md memory directory."""
        return os.getenv("CLAUDE_DIR", ".claude")

    @property
    def data_dir(self) -> str:
        """Path to data directory for sessions and logs."""
        return os.getenv("DATA_DIR", "data")

    @property
    def environment(self) -> str:
        """Environment: development, staging, or production."""
        return os.getenv("ENVIRONMENT", "development")

    @property
    def log_level(self) -> str:
        """Logging level."""
        return os.getenv("LOG_LEVEL", "INFO")

    @property
    def enable_scheduling(self) -> bool:
        """Whether to enable proactive scheduling."""
        return os.getenv("ENABLE_SCHEDULING", "false").lower() == "true"


# Global config instance
config = Config()
