"""
Playwright session manager for browser automation.
Handles authentication, session persistence, and browser context management.
"""

import logging
from pathlib import Path
from typing import Optional, Tuple
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page, Playwright
import time
import random

logger = logging.getLogger(__name__)


class PlaywrightManager:
    """Manages Playwright browser sessions with persistent authentication."""

    def __init__(self, data_dir: str = "data/sessions", headless: bool = True):
        """
        Initialize the Playwright manager.

        Args:
            data_dir: Directory to store session files
            headless: Run browser in headless mode (no GUI)
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None

    def __enter__(self):
        """Context manager entry."""
        self.playwright = sync_playwright().start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources."""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def get_session_path(self, store_name: str) -> Path:
        """Get path to session file for a store."""
        return self.data_dir / f"{store_name}_auth.json"

    def has_session(self, store_name: str) -> bool:
        """Check if a valid session exists for a store."""
        session_path = self.get_session_path(store_name)
        return session_path.exists()

    def create_browser(self) -> Browser:
        """Create a new browser instance with stealth settings."""
        if not self.playwright:
            self.playwright = sync_playwright().start()

        # Launch with stealth settings to avoid bot detection
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',  # Hide automation
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )
        logger.info(f"Browser created (headless={self.headless})")
        return self.browser

    def create_context(
        self,
        store_name: Optional[str] = None,
        viewport: Optional[dict] = None
    ) -> Tuple[Browser, BrowserContext, Page]:
        """
        Create a browser context, optionally loading saved session.

        Args:
            store_name: Store name to load session for (optional)
            viewport: Custom viewport size (optional)

        Returns:
            Tuple of (browser, context, page)
        """
        if not self.browser:
            self.create_browser()

        # Load session if it exists
        storage_state = None
        if store_name and self.has_session(store_name):
            storage_state = str(self.get_session_path(store_name))
            logger.info(f"Loading session for {store_name}")

        # Default viewport - looks like a real browser
        if viewport is None:
            viewport = {"width": 1920, "height": 1080}

        # Create context with realistic user agent and additional stealth settings
        context = self.browser.new_context(
            storage_state=storage_state,
            viewport=viewport,
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-GB",  # UK locale for UK stores
            timezone_id="Europe/London",  # UK timezone
            permissions=["geolocation"],  # Normal browser permissions
            extra_http_headers={
                "Accept-Language": "en-GB,en;q=0.9",
            }
        )

        # Additional stealth: hide webdriver property
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = context.new_page()
        return self.browser, context, page

    def save_session(self, context: BrowserContext, store_name: str):
        """
        Save browser context session to file.

        Args:
            context: Browser context to save
            store_name: Store name for session file
        """
        session_path = self.get_session_path(store_name)
        context.storage_state(path=str(session_path))
        logger.info(f"Session saved for {store_name} to {session_path}")

    def clear_session(self, store_name: str):
        """Delete saved session for a store."""
        session_path = self.get_session_path(store_name)
        if session_path.exists():
            session_path.unlink()
            logger.info(f"Session cleared for {store_name}")

    @staticmethod
    def human_delay(min_ms: int = 500, max_ms: int = 2000):
        """
        Add a random delay to mimic human behavior.

        Args:
            min_ms: Minimum delay in milliseconds
            max_ms: Maximum delay in milliseconds
        """
        delay = random.uniform(min_ms, max_ms) / 1000
        time.sleep(delay)

    @staticmethod
    def is_logged_in(page: Page, store_name: str) -> bool:
        """
        Check if user is logged in by looking for common indicators.

        Args:
            page: Playwright page object
            store_name: Store name ('tesco' or 'ocado')

        Returns:
            True if appears to be logged in, False otherwise
        """
        url = page.url.lower()

        # Primary check: if we're NOT on a login page, assume logged in
        login_indicators = ["login", "signin", "sign-in", "register", "auth"]
        if any(indicator in url for indicator in login_indicators):
            logger.warning(f"Detected login page URL: {url}")
            return False

        # If we made it past login check, we're likely logged in
        logger.info(f"No login indicators found in URL: {url}")
        return True

    def navigate_and_check(
        self,
        page: Page,
        url: str,
        store_name: str,
        wait_for: Optional[str] = None
    ) -> bool:
        """
        Navigate to URL and check if logged in.

        Args:
            page: Playwright page object
            url: URL to navigate to
            store_name: Store name
            wait_for: Optional selector to wait for after navigation

        Returns:
            True if logged in, False if redirect to login
        """
        logger.info(f"Navigating to {url}")
        page.goto(url, wait_until="networkidle")

        if wait_for:
            try:
                page.wait_for_selector(wait_for, timeout=5000)
            except:
                logger.warning(f"Element '{wait_for}' not found after navigation")

        self.human_delay(1000, 2000)

        logged_in = self.is_logged_in(page, store_name)
        if not logged_in:
            logger.warning(f"Not logged in to {store_name} - may need to re-authenticate")

        return logged_in
