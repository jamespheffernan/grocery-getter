#!/usr/bin/env python3
"""
Interactive authentication setup for grocery stores.
Run this script once to log in to Tesco and Ocado, then sessions are saved for automation.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.stores.playwright_manager import PlaywrightManager
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def setup_store_auth(store_name: str, url: str):
    """
    Interactive authentication setup for a store.

    Args:
        store_name: Name of the store ('tesco' or 'ocado')
        url: URL to navigate to for login
    """
    print(f"\n{'='*60}")
    print(f"Setting up authentication for {store_name.upper()}")
    print(f"{'='*60}\n")

    with PlaywrightManager(headless=False) as pm:  # Visible browser for login
        browser, context, page = pm.create_context()

        print(f"Opening {url} in your browser...")
        page.goto(url, wait_until="networkidle")

        print(f"\n{'='*60}")
        print(f"PLEASE LOG IN TO {store_name.upper()}")
        print(f"{'='*60}")
        print(f"\nInstructions:")
        print(f"1. Log in using your {store_name} account")
        print(f"2. Complete any 2FA/verification if required")
        print(f"3. Wait until you're on the main logged-in page")
        print(f"4. Come back here and press ENTER")
        print(f"\nDO NOT close the browser window!\n")

        input("Press ENTER once you're logged in and on the main page...")

        # Check if login was successful
        if pm.is_logged_in(page, store_name):
            print(f"\n✅ Successfully detected login for {store_name}!")

            # Save the session
            pm.save_session(context, store_name)
            print(f"✅ Session saved to: {pm.get_session_path(store_name)}")

            print(f"\nYou can now use this session for automated shopping!")
        else:
            print(f"\n⚠️  Warning: Could not confirm you're logged in to {store_name}.")
            print(f"The session was saved anyway - you can test it later.")
            pm.save_session(context, store_name)

        print(f"\nClosing browser...")


def main():
    """Main function to set up authentication for all stores."""
    print("\n" + "="*60)
    print("GROCERY SHOPPER - STORE AUTHENTICATION SETUP")
    print("="*60)
    print("\nThis script will help you set up authentication for:")
    print("  • Tesco")
    print("  • Ocado")
    print("\nYou'll need your login credentials for each store.")
    print("Sessions will be saved and reused for automation.\n")

    stores = [
        ("tesco", "https://www.tesco.com/groceries/"),
        ("ocado", "https://www.ocado.com/")
    ]

    for store_name, url in stores:
        try:
            response = input(f"\nSet up {store_name.upper()}? (y/n): ").strip().lower()
            if response == 'y':
                setup_store_auth(store_name, url)
            else:
                print(f"Skipping {store_name}")
        except KeyboardInterrupt:
            print(f"\n\nInterrupted during {store_name} setup.")
            break
        except Exception as e:
            logger.error(f"Error setting up {store_name}: {e}")
            print(f"\n❌ Error setting up {store_name}: {e}")
            continue

    print("\n" + "="*60)
    print("SETUP COMPLETE!")
    print("="*60)
    print("\nYou can now run the test script to verify:")
    print("  python scripts/test_store_connection.py")
    print()


if __name__ == "__main__":
    main()
