"""
Data Fetcher CLI - Command line interface for manual data fetching
"""
import asyncio
import argparse
from datetime import datetime

from services.data_fetcher.service import DataFetcherService
from common.logging_utils import setup_logging, get_logger
from common.firebase_client import initialize_firebase

# Setup logging
setup_logging()
logger = get_logger(__name__)


async def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Fetch market data")
    
    parser.add_argument(
        '--ticker',
        type=str,
        help='Specific ticker to fetch (e.g., RELIANCE)'
    )
    
    parser.add_argument(
        '--interval',
        type=str,
        choices=['15min', '1hr', '1day'],
        help='Data interval to fetch'
    )
    
    parser.add_argument(
        '--days',
        type=int,
        help='Number of days to fetch (overrides config)'
    )
    
    parser.add_argument(
        '--all',
        action='store_true',
        help='Fetch all tickers and intervals from config'
    )
    
    parser.add_argument(
        '--real',
        action='store_true',
        help='Use real data source (Yahoo Finance) instead of mock data'
    )
    
    args = parser.parse_args()
    
    # Initialize Firebase
    logger.info("🔥 Initializing Firebase...")
    initialize_firebase()
    
    # Create service (mock by default, real if --real flag)
    use_mock = not args.real
    service = DataFetcherService(use_mock=use_mock)
    
    logger.info("🚀 Starting data fetch...")
    start_time = datetime.now()
    
    if args.all:
        # Fetch all tickers
        await service.fetch_all_tickers()
    
    elif args.ticker:
        # Fetch specific ticker
        if args.interval:
            await service.fetch_ticker_data(
                ticker=args.ticker,
                interval=args.interval,
                duration_days=args.days
            )
        else:
            # Fetch all intervals for this ticker
            for interval in ['15min', '1hr', '1day']:
                await service.fetch_ticker_data(
                    ticker=args.ticker,
                    interval=interval,
                    duration_days=args.days
                )
    
    else:
        logger.error("❌ Please specify --ticker or --all")
        parser.print_help()
        return
    
    duration = (datetime.now() - start_time).total_seconds()
    logger.info(f"✅ Data fetch completed in {duration:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())