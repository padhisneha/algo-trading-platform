"""
Portfolio Manager CLI
"""
import argparse
import asyncio

from services.portfolio_manager.engine import PortfolioManager
from common.logging_utils import setup_logging, get_logger
from common.firebase_client import initialize_firebase

# Setup logging
setup_logging()
logger = get_logger(__name__)


async def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="Portfolio Manager CLI")
    
    parser.add_argument(
        '--monitor',
        action='store_true',
        help='Monitor all open positions'
    )
    
    parser.add_argument(
        '--user',
        type=str,
        help='Show portfolio for specific user'
    )
    
    parser.add_argument(
        '--close',
        type=str,
        help='Close position by ID'
    )
    
    parser.add_argument(
        '--refresh',
        action='store_true',
        help='Refresh all portfolio summaries'
    )
    
    args = parser.parse_args()
    
    # Initialize Firebase
    logger.info("🔥 Initializing Firebase...")
    initialize_firebase()
    
    # Create manager
    manager = PortfolioManager()
    
    if args.monitor:
        logger.info("👁️ Monitoring all open positions...")
        await manager.monitor_all_positions()
        logger.info("✅ Monitoring complete")
    
    elif args.user:
        logger.info(f"📊 Getting portfolio for user: {args.user}")
        portfolio = manager.get_user_portfolio(args.user)
        
        if portfolio:
            print(f"\n{'='*70}")
            print(f"PORTFOLIO: {args.user}")
            print('='*70)
            print(f"Total Invested:   ₹{portfolio.totalInvested:,.2f}")
            print(f"Current Value:    ₹{portfolio.currentValue:,.2f}")
            print(f"Cash Available:   ₹{portfolio.cashAvailable:,.2f}")
            print(f"Total P&L:        ₹{portfolio.totalPnL:,.2f} ({portfolio.totalPnLPercent:.2f}%)")
            print(f"Open Positions:   {portfolio.openPositions}")
            print(f"Closed Trades:    {portfolio.closedTrades}")
            print(f"Win Rate:         {portfolio.winRate:.2f}%")
            print('='*70)
            
            # Show open positions
            positions = manager.get_open_positions(args.user)
            if positions:
                print(f"\nOPEN POSITIONS ({len(positions)}):")
                print('-'*70)
                for pos in positions:
                    pos = manager.update_position_prices(pos)
                    print(f"{pos.ticker:10} | Qty: {pos.quantity:4} | "
                          f"Entry: ₹{pos.avgEntryPrice:8,.2f} | "
                          f"Current: ₹{pos.currentPrice:8,.2f} | "
                          f"P&L: ₹{pos.unrealizedPnL:8,.2f} ({pos.unrealizedPnLPercent:6.2f}%)")
        else:
            logger.warning(f"No portfolio found for user: {args.user}")
    
    elif args.close:
        logger.info(f"Closing position: {args.close}")
        # Need user_id - this is a simplified version
        logger.error("--close requires --user parameter")
    
    elif args.refresh:
        logger.info("🔄 Refreshing all portfolios...")
        from common.firebase_client import get_firestore
        db = get_firestore()
        
        portfolios = db.collection('portfolios').stream()
        count = 0
        
        for portfolio_doc in portfolios:
            user_id = portfolio_doc.id
            await manager.update_portfolio_summary(user_id)
            count += 1
        
        logger.info(f"✅ Refreshed {count} portfolios")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())