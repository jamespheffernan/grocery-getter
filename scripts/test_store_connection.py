#!/usr/bin/env python3
"""
Test script to validate store authentication and basic automation.
Run after setup_auth.py to verify sessions work.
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


def test_tesco():
    """Test Tesco session and basic navigation."""
    print("\n" + "="*60)
    print("TESTING TESCO")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:  # Visible for testing
        if not pm.has_session("tesco"):
            print("❌ No Tesco session found. Run setup_auth.py first.")
            return False

        print("Loading saved Tesco session...")
        browser, context, page = pm.create_context(store_name="tesco")

        try:
            # Navigate to groceries page
            print("Navigating to Tesco groceries...")
            page.goto("https://www.tesco.com/groceries/", wait_until="domcontentloaded", timeout=30000)
            pm.human_delay(2000, 3000)

            current_url = page.url
            print(f"Current URL: {current_url}")

            # Check if we're logged in
            logged_in = pm.is_logged_in(page, "tesco")

            if logged_in:
                print("✅ Successfully loaded with Tesco session!")

                # Try to navigate to basket
                print("\nNavigating to basket...")
                try:
                    page.goto("https://www.tesco.com/groceries/en-GB/trolley", wait_until="domcontentloaded", timeout=30000)
                    pm.human_delay(2000, 3000)
                    print(f"Basket URL: {page.url}")
                except Exception as e:
                    print(f"⚠️  Could not navigate to basket (might be access restrictions): {e}")
                    print("But session is still valid!")

                print("✅ Tesco authentication is working!")

                # Update session (in case it was refreshed)
                pm.save_session(context, "tesco")
                return True
            else:
                print("❌ Tesco session expired or invalid. Re-run setup_auth.py")
                return False

        except Exception as e:
            print(f"❌ Error testing Tesco: {e}")
            logger.error(f"Tesco test error: {e}")
            return False


def test_ocado():
    """Test Ocado session and basic navigation."""
    print("\n" + "="*60)
    print("TESTING OCADO")
    print("="*60 + "\n")

    with PlaywrightManager(headless=False) as pm:  # Visible for testing
        if not pm.has_session("ocado"):
            print("❌ No Ocado session found. Run setup_auth.py first.")
            return False

        print("Loading saved Ocado session...")
        browser, context, page = pm.create_context(store_name="ocado")

        try:
            # Navigate to homepage
            print("Navigating to Ocado homepage...")
            page.goto("https://www.ocado.com/", wait_until="domcontentloaded", timeout=30000)
            pm.human_delay(2000, 3000)

            current_url = page.url
            print(f"Current URL: {current_url}")

            # Check if we're logged in
            logged_in = pm.is_logged_in(page, "ocado")

            if logged_in:
                print("✅ Successfully loaded with Ocado session!")

                # Try to navigate to trolley
                print("\nNavigating to trolley...")
                try:
                    page.goto("https://www.ocado.com/trolley", wait_until="domcontentloaded", timeout=30000)
                    pm.human_delay(2000, 3000)
                    print(f"Trolley URL: {page.url}")
                except Exception as e:
                    print(f"⚠️  Could not navigate to trolley: {e}")
                    print("But session is still valid!")

                print("✅ Ocado authentication is working!")

                # Update session (in case it was refreshed)
                pm.save_session(context, "ocado")
                return True
            else:
                print("❌ Ocado session expired or invalid. Re-run setup_auth.py")
                return False

        except Exception as e:
            print(f"❌ Error testing Ocado: {e}")
            logger.error(f"Ocado test error: {e}")
            return False


def main():
    """Main test function."""
    print("\n" + "="*60)
    print("STORE CONNECTION TEST")
    print("="*60)
    print("\nThis will test your saved sessions for Tesco and Ocado.")
    print("Browsers will open in visible mode so you can see what's happening.\n")

    results = {}

    # Test Tesco
    try:
        results['tesco'] = test_tesco()
    except Exception as e:
        logger.error(f"Error testing Tesco: {e}")
        results['tesco'] = False

    # Test Ocado
    try:
        results['ocado'] = test_ocado()
    except Exception as e:
        logger.error(f"Error testing Ocado: {e}")
        results['ocado'] = False

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60 + "\n")

    for store, success in results.items():
        status = "✅ WORKING" if success else "❌ FAILED"
        print(f"{store.upper()}: {status}")

    if all(results.values()):
        print("\n🎉 All stores are working! You're ready to proceed.")
        print("\nNext step: Implement store-specific automation (Phase 3)")
    else:
        print("\n⚠️  Some stores failed. Re-run setup_auth.py for failed stores.")

    print()


if __name__ == "__main__":
    main()
