"""
Scanner CLI - Command line interface for running scans
"""
import asyncio
import argparse

from services.scanner.engine import ScannerEngine
from common.logging_utils import setup_logging, get_logger
from common.firebase_client import initialize_firebase

# Setup logging
setup_logging()
logger = get_logger(__name__)


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Run strategy scans")
    
    parser.add_argument(
        '--ticker',
        type=str,
        help='Specific ticker to scan'
    )
    
    parser.add_argument(
        '--interval',
        type=str,
        choices=['15min', '1hr', '1day'],
        default='1day',
        help='Data interval to scan'
    )
    
    parser.add_argument(
        '--strategy',
        type=str,
        help='Specific strategy to run (default: all strategies)'
    )
    
    parser.add_argument(
        '--all',
        action='store_true',
        help='Scan all tickers'
    )
    
    args = parser.parse_args()
    
    # Initialize Firebase
    logger.info("🔥 Initializing Firebase...")
    initialize_firebase()
    
    # Create scanner engine
    scanner = ScannerEngine()
    
    logger.info(f"🔍 Available strategies: {scanner.strategy_loader.list_strategies()}")
    logger.info("🚀 Starting scan...")
    
    if args.all:
        # Scan all tickers
        strategies = [args.strategy] if args.strategy else None
        signals = scanner.scan_all_tickers(
            interval=args.interval,
            strategies=strategies
        )
        
        # Display results
        print(f"\n{'='*70}")
        print(f"SCAN RESULTS: {len(signals)} signals generated")
        print('='*70)
        
        for signal in signals:
            print(f"\n{signal.type.upper()}: {signal.ticker}")
            print(f"  Price: ₹{signal.price:.2f}")
            print(f"  Target: ₹{signal.target:.2f}")
            print(f"  Stop Loss: ₹{signal.stopLoss:.2f}")
            print(f"  Confidence: {signal.confidence}%")
            print(f"  Risk Score: {signal.riskScore}")
            print(f"  Strategy: {signal.strategyId}")
            print(f"  Reasoning: {signal.reasoning}")
    
    elif args.ticker:
        # Scan specific ticker
        strategy = args.strategy or scanner.strategy_loader.list_strategies()[0]
        signal = scanner.scan_ticker(
            ticker=args.ticker,
            interval=args.interval,
            strategy_name=strategy
        )
        
        if signal:
            print(f"\n{'='*70}")
            print(f"{signal.type.upper()} SIGNAL: {signal.ticker}")
            print('='*70)
            print(f"Price: ₹{signal.price:.2f}")
            print(f"Target: ₹{signal.target:.2f}")
            print(f"Stop Loss: ₹{signal.stopLoss:.2f}")
            print(f"Confidence: {signal.confidence}%")
            print(f"Risk Score: {signal.riskScore}")
            print(f"Reasoning: {signal.reasoning}")
        else:
            print(f"\n❌ No signal generated for {args.ticker}")
    
    else:
        logger.error("Please specify --ticker or --all")
        parser.print_help()
    
    logger.info("✅ Scan completed")


if __name__ == "__main__":
    main()