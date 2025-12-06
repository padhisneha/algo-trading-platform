"""
Scheduled Jobs - Background tasks that run automatically
"""
import asyncio
from datetime import datetime

from services.data_fetcher.service import DataFetcherService
from services.scanner.engine import ScannerEngine
from services.portfolio_manager.engine import PortfolioManager
from common.firebase_client import get_firestore
from common.logging_utils import get_logger

logger = get_logger(__name__)


def fetch_15min_data():
    """Fetch 15-minute data for all tickers"""
    try:
        logger.info("📥 Starting 15-minute data fetch job")
        
        async def fetch():
            service = DataFetcherService(use_mock=True)  # Change to False for real data
            await service.fetch_all_tickers(interval='15min')
        
        asyncio.run(fetch())
        logger.info("✅ 15-minute data fetch completed")
        
    except Exception as e:
        logger.error(f"❌ Error in 15-minute data fetch: {e}")


def fetch_1hr_data():
    """Fetch 1-hour data for all tickers"""
    try:
        logger.info("📥 Starting 1-hour data fetch job")
        
        async def fetch():
            service = DataFetcherService(use_mock=True)
            await service.fetch_all_tickers(interval='1hr')
        
        asyncio.run(fetch())
        logger.info("✅ 1-hour data fetch completed")
        
    except Exception as e:
        logger.error(f"❌ Error in 1-hour data fetch: {e}")


def fetch_daily_data():
    """Fetch daily data for all tickers"""
    try:
        logger.info("📥 Starting daily data fetch job")
        
        async def fetch():
            service = DataFetcherService(use_mock=True)
            await service.fetch_all_tickers(interval='1day')
        
        asyncio.run(fetch())
        logger.info("✅ Daily data fetch completed")
        
    except Exception as e:
        logger.error(f"❌ Error in daily data fetch: {e}")


def run_strategy_scans():
    """Run all strategy scans"""
    try:
        logger.info("🔍 Starting strategy scan job")
        
        scanner = ScannerEngine()
        
        # Scan on different intervals
        for interval in ['15min', '1hr', '1day']:
            signals = scanner.scan_all_tickers(interval=interval)
            logger.info(f"Generated {len(signals)} signals for {interval}")
        
        logger.info("✅ Strategy scan completed")
        
    except Exception as e:
        logger.error(f"❌ Error in strategy scan: {e}")


def monitor_open_positions():
    """Monitor open positions for stop-loss/target hits"""
    try:
        logger.info("👁️ Starting position monitoring job")
        
        async def monitor():
            manager = PortfolioManager()
            await manager.monitor_all_positions()
        
        asyncio.run(monitor())
        logger.info("✅ Position monitoring completed")
        
    except Exception as e:
        logger.error(f"❌ Error in position monitoring: {e}")


def cleanup_expired_signals():
    """Mark expired signals"""
    try:
        logger.info("🧹 Cleaning up expired signals")
        
        db = get_firestore()
        
        # Get expired signals
        query = db.collection('signals')\
            .where('status', '==', 'pending')\
            .where('expiresAt', '<=', datetime.now())
        
        docs = query.stream()
        
        count = 0
        for doc in docs:
            doc.reference.update({'status': 'expired'})
            count += 1
        
        logger.info(f"✅ Marked {count} signals as expired")
        
    except Exception as e:
        logger.error(f"❌ Error in cleanup: {e}")


def update_all_portfolios():
    """Update portfolio summaries for all users"""
    try:
        logger.info("📊 Updating all portfolios")
        
        async def update():
            db = get_firestore()
            manager = PortfolioManager()
            
            # Get all portfolios
            portfolios = db.collection('portfolios').stream()
            
            count = 0
            for portfolio_doc in portfolios:
                user_id = portfolio_doc.id
                await manager.update_portfolio_summary(user_id)
                count += 1
            
            logger.info(f"✅ Updated {count} portfolios")
        
        asyncio.run(update())
        
    except Exception as e:
        logger.error(f"❌ Error updating portfolios: {e}")


def market_open_setup():
    """Run at market open - prepare for trading day"""
    try:
        logger.info("🌅 Market open setup")
        
        # Fetch latest data
        fetch_daily_data()
        
        # Run initial scans
        run_strategy_scans()
        
        logger.info("✅ Market open setup completed")
        
    except Exception as e:
        logger.error(f"❌ Error in market open setup: {e}")


def market_close_cleanup():
    """Run at market close - end of day cleanup"""
    try:
        logger.info("🌆 Market close cleanup")
        
        # Final data fetch
        fetch_daily_data()
        
        # Update all portfolios
        update_all_portfolios()
        
        # Cleanup expired signals
        cleanup_expired_signals()
        
        logger.info("✅ Market close cleanup completed")
        
    except Exception as e:
        logger.error(f"❌ Error in market close cleanup: {e}")