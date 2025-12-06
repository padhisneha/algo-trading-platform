"""
Trading Engine CLI
"""
import argparse
import asyncio

from services.trader.engine import TradingEngine
from common.logging_utils import setup_logging, get_logger
from common.firebase_client import initialize_firebase

# Setup logging
setup_logging()
logger = get_logger(__name__)


async def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Trading Engine CLI")
    
    parser.add_argument(
        '--signal',
        type=str,
        help='Execute trade for signal ID'
    )
    
    parser.add_argument(
        '--user',
        type=str,
        required=True,
        help='User ID'
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        choices=['auto', 'manual', 'paper'],
        default='paper',
        help='Trading mode'
    )
    
    parser.add_argument(
        '--quantity',
        type=int,
        help='Number of shares (optional)'
    )
    
    args = parser.parse_args()
    
    # Initialize Firebase
    logger.info("🔥 Initializing Firebase...")
    initialize_firebase()
    
    # Create engine
    engine = TradingEngine()
    
    if args.signal:
        logger.info(f"💰 Executing trade for signal: {args.signal}")
        
        trade = await engine.execute_signal(
            signal_id=args.signal,
            user_id=args.user,
            mode=args.mode,
            quantity=args.quantity
        )
        
        if trade:
            print(f"\n{'='*70}")
            print(f"TRADE EXECUTED")
            print('='*70)
            print(f"Trade ID:     {trade.tradeId}")
            print(f"Ticker:       {trade.ticker}")
            print(f"Direction:    {trade.direction.upper()}")
            print(f"Quantity:     {trade.quantity}")
            print(f"Price:        ₹{trade.price:.2f}")
            print(f"Total Amount: ₹{trade.totalAmount:,.2f}")
            print(f"Mode:         {trade.tradingMode}")
            print(f"Status:       {trade.status}")
            print('='*70)
        else:
            logger.error("❌ Trade execution failed")
    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())