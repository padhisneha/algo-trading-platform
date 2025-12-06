"""
Backtester CLI - Command line interface for running backtests
"""
import argparse
from datetime import datetime
from dateutil import parser

from services.backtester.engine import BacktestEngine
from common.logging_utils import setup_logging, get_logger
from common.firebase_client import initialize_firebase

# Setup logging
setup_logging()
logger = get_logger(__name__)


def main():
    """Main CLI entry point"""
    arg_parser = argparse.ArgumentParser(description="Run strategy backtests")
    
    arg_parser.add_argument(
        '--ticker',
        type=str,
        required=True,
        help='Ticker to backtest'
    )
    
    arg_parser.add_argument(
        '--strategy',
        type=str,
        required=True,
        help='Strategy to test'
    )
    
    arg_parser.add_argument(
        '--interval',
        type=str,
        choices=['15min', '1hr', '1day'],
        default='1day',
        help='Data interval'
    )
    
    arg_parser.add_argument(
        '--start',
        type=str,
        required=True,
        help='Start date (YYYY-MM-DD)'
    )
    
    arg_parser.add_argument(
        '--end',
        type=str,
        required=True,
        help='End date (YYYY-MM-DD)'
    )
    
    arg_parser.add_argument(
        '--capital',
        type=float,
        default=100000,
        help='Initial capital'
    )
    
    args = arg_parser.parse_args()
    
    # Initialize Firebase
    logger.info("🔥 Initializing Firebase...")
    initialize_firebase()
    
    # Parse dates
    start_date = parser.parse(args.start)
    end_date = parser.parse(args.end)
    
    # Create engine
    engine = BacktestEngine()
    
    logger.info("🚀 Starting backtest...")
    logger.info(f"Ticker: {args.ticker}")
    logger.info(f"Strategy: {args.strategy}")
    logger.info(f"Period: {start_date.date()} to {end_date.date()}")
    logger.info(f"Initial Capital: ₹{args.capital:,.2f}")
    
    # Run backtest
    import uuid
    backtest_id = str(uuid.uuid4())
    
    try:
        result = engine.run_backtest(
            backtest_id=backtest_id,
            ticker=args.ticker,
            strategy_name=args.strategy,
            interval=args.interval,
            start_date=start_date,
            end_date=end_date,
            initial_capital=args.capital,
            strategy_config=None,
            user_id="cli_user"
        )
        
        # Display results
        metrics = result['results']
        
        print(f"\n{'='*70}")
        print(f"BACKTEST RESULTS: {args.ticker} - {args.strategy}")
        print('='*70)
        print(f"\nCapital:")
        print(f"  Initial: ₹{args.capital:,.2f}")
        print(f"  Final:   ₹{metrics['totalPnL'] + args.capital:,.2f}")
        print(f"  P&L:     ₹{metrics['totalPnL']:,.2f} ({metrics['totalPnLPercent']:.2f}%)")
        
        print(f"\nTrades:")
        print(f"  Total:   {metrics['totalTrades']}")
        print(f"  Winners: {metrics['winningTrades']}")
        print(f"  Losers:  {metrics['losingTrades']}")
        print(f"  Win Rate: {metrics['winRate']:.2f}%")
        
        print(f"\nPerformance:")
        print(f"  Avg P&L per Trade: ₹{metrics['avgPnL']:,.2f}")
        print(f"  Avg Win:  ₹{metrics['avgWinningTrade']:,.2f}")
        print(f"  Avg Loss: ₹{metrics['avgLosingTrade']:,.2f}")
        print(f"  Profit Factor: {metrics['profitFactor']:.2f}")
        
        print(f"\nRisk Metrics:")
        print(f"  Max Drawdown: {metrics['maxDrawdown']:.2f}%")
        print(f"  Sharpe Ratio: {metrics['sharpeRatio']:.2f}")
        print(f"  CAGR: {metrics['cagr']:.2f}%")
        
        print(f"\n{'='*70}")
        print(f"Backtest ID: {backtest_id}")
        print('='*70)
        
    except Exception as e:
        logger.error(f"❌ Backtest failed: {e}")
        return 1
    
    logger.info("✅ Backtest completed successfully")
    return 0


if __name__ == "__main__":
    exit(main())