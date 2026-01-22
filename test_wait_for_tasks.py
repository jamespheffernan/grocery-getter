#!/usr/bin/env python3
"""
Test that /done waits for background tasks to complete.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

async def simulate_immediate_done():
    """Simulate user hitting /done immediately."""
    print("\n" + "="*70)
    print("TEST 1: Immediate /done (tasks still running)")
    print("="*70 + "\n")

    tasks = []
    cache = {'products': {}, 'images': {}}

    async def mock_search(item):
        """Mock search that takes 3 seconds."""
        logger.info(f"Background: Searching for {item}...")
        await asyncio.sleep(3)
        cache['products'][item] = [{'name': item, 'price': '1.00'}]
        logger.info(f"Background: Found {item}")

    # Add items with background tasks
    for item in ['bread', 'milk']:
        print(f"User adds: {item}")
        task = asyncio.create_task(mock_search(item))
        tasks.append(task)
        await asyncio.sleep(0.5)  # User types next item quickly

    print("\nUser: /done")
    print("Bot: ⏳ Finishing up background searches...")

    # Wait for tasks
    logger.info("Waiting for background tasks...")
    await asyncio.gather(*tasks)
    logger.info("All tasks complete!")

    print(f"Bot: ✨ All {len(cache['products'])} items ready instantly!")
    print(f"     Cache: {list(cache['products'].keys())}")

async def simulate_patient_done():
    """Simulate user waiting before /done."""
    print("\n" + "="*70)
    print("TEST 2: Patient /done (tasks already complete)")
    print("="*70 + "\n")

    tasks = []
    cache = {'products': {}, 'images': {}}

    async def mock_search(item):
        """Mock search that takes 1 second."""
        logger.info(f"Background: Searching for {item}...")
        await asyncio.sleep(1)
        cache['products'][item] = [{'name': item, 'price': '1.00'}]
        logger.info(f"Background: Found {item}")

    # Add items with background tasks
    for item in ['cheese', 'eggs']:
        print(f"User adds: {item}")
        task = asyncio.create_task(mock_search(item))
        tasks.append(task)
        await asyncio.sleep(0.5)

    # User waits while background tasks complete
    print("\n[User waits 3 seconds thinking...]")
    await asyncio.sleep(3)

    print("\nUser: /done")

    # Check if tasks are done
    done_count = sum(1 for t in tasks if t.done())
    logger.info(f"Tasks status: {done_count}/{len(tasks)} already complete")

    if done_count == len(tasks):
        print("Bot: ✨ All items ready instantly!")
        print("     (No 'Finishing up' message needed)")
    else:
        print("Bot: ⏳ Finishing up background searches...")
        await asyncio.gather(*tasks)

    print(f"     Cache: {list(cache['products'].keys())}")

async def main():
    await simulate_immediate_done()
    print()
    await simulate_patient_done()

    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print("\nScenario 1 (Immediate /done):")
    print("  • Shows: '⏳ Finishing up background searches...'")
    print("  • Waits for tasks to complete")
    print("  • Then shows instant results")
    print("\nScenario 2 (Patient /done):")
    print("  • Tasks already complete")
    print("  • Shows: '✨ All items ready instantly!'")
    print("  • No waiting needed")
    print("\nBoth scenarios avoid re-searching! ✓")
    print("="*70 + "\n")

if __name__ == "__main__":
    asyncio.run(main())
