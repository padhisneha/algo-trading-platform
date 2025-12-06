"""
Master Test Runner
"""
import asyncio
import sys

from tests.test_data_setup import main as setup_data
from tests.test_integration import main as run_integration
from tests.test_e2e import main as run_e2e
from common.logging_utils import setup_logging

setup_logging()


async def run_all_tests():
    """Run complete test suite"""
    
    print("\n" + "="*70)
    print("ALGO TRADING PLATFORM - COMPLETE TEST SUITE")
    print("="*70 + "\n")
    
    # Step 1: Setup test data
    print("Setting up test data...")
    await setup_data()
    
    print("\nWaiting 2 seconds...\n")
    await asyncio.sleep(2)
    
    # Step 2: Run integration tests
    print("Running integration tests...")
    result = await run_integration()
    
    if result != 0:
        print("\n❌ Integration tests failed. Stopping.")
        return result
    
    print("\nWaiting 2 seconds...\n")
    await asyncio.sleep(2)
    
    # Step 3: Run E2E test
    print("Running end-to-end test...")
    await run_e2e()
    
    print("\n" + "="*70)
    print("ALL TESTS COMPLETED SUCCESSFULLY! 🎉")
    print("="*70 + "\n")
    
    return 0


if __name__ == "__main__":
    result = asyncio.run(run_all_tests())
    sys.exit(result)