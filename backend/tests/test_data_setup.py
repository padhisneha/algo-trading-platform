"""
Setup test data in Firebase
"""
import asyncio
from datetime import datetime, timedelta
import uuid

from common.firebase_client import initialize_firebase, get_firestore
from common.logging_utils import setup_logging, get_logger

setup_logging()
logger = get_logger(__name__)


async def setup_test_user():
    """Create a test user with configuration"""
    
    db = get_firestore()
    
    user_id = "test_user_001"
    
    # Create user
    user_data = {
        'userId': user_id,
        'email': 'test@example.com',
        'name': 'Test User',
        'role': 'customer',
        'isActive': True,
        'createdAt': datetime.now(),
        'updatedAt': datetime.now(),
        'lastLoginAt': datetime.now()
    }
    
    db.collection('users').document(user_id).set(user_data)
    logger.info(f"✅ Created test user: {user_id}")
    
    # Create customer config
    config_data = {
        'userId': user_id,
        'tradingMode': 'paper',
        'riskAppetite': 'medium',
        'maxPortfolioValue': 100000,
        'maxPerTrade': 10000,
        'maxConcurrentTrades': 5,
        'availableFunds': 100000,
        'tickers': ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK'],
        'enabledStrategies': ['ma_crossover', 'rsi_strategy', 'breakout'],
        'notifications': {
            'email': True,
            'sms': False,
            'push': True,
            'signalAlerts': True,
            'executionAlerts': True
        },
        'updatedAt': datetime.now()
    }
    
    db.collection('customer_configs').document(user_id).set(config_data)
    logger.info(f"✅ Created customer config for: {user_id}")
    
    # Create initial portfolio
    portfolio_data = {
        'userId': user_id,
        'totalInvested': 0,
        'currentValue': 0,
        'cashAvailable': 100000,
        'totalPnL': 0,
        'totalPnLPercent': 0,
        'openPositions': 0,
        'closedTrades': 0,
        'winRate': 0,
        'lastUpdated': datetime.now()
    }
    
    db.collection('portfolios').document(user_id).set(portfolio_data)
    logger.info(f"✅ Created portfolio for: {user_id}")
    
    return user_id


async def setup_system_config():
    """Create system configuration"""
    
    db = get_firestore()
    
    config_data = {
        'dataSources': {
            'primary': 'mock',
            'fallbacks': ['yahoo_finance'],
            'rateLimits': {
                'yahoo_finance': {'requestsPerMinute': 60},
                'mock': {'requestsPerMinute': 1000}
            }
        },
        'globalTickers': [
            'RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK',
            'SBIN', 'HINDUNILVR', 'ITC', 'BHARTIARTL', 'KOTAKBANK'
        ],
        'enabledStrategies': [
            'ma_crossover', 'rsi_strategy', 'breakout', 'macd_strategy', 'bollinger_bands'
        ],
        'tradingHours': {
            'marketOpen': '09:15',
            'marketClose': '15:30',
            'timezone': 'Asia/Kolkata',
            'holidays': []
        },
        'schedules': {
            'dataFetch15min': '*/15 9-15 * * 1-5',
            'dataFetch1hr': '0 9-15 * * 1-5',
            'dataFetchDaily': '30 15 * * 1-5',
            'strategyScan': '*/30 9-15 * * 1-5',
            'positionMonitor': '*/2 9-15 * * 1-5',
            'dividendScan': '0 8 * * *'
        },
        'features': {
            'autoTrading': True,
            'paperTrading': True,
            'llmInsights': False,
            'dividendScanning': False
        },
        'maintenanceMode': False,
        'version': '1.0.0'
    }
    
    db.collection('config').document('system').set(config_data)
    logger.info("✅ Created system config")


async def cleanup_test_data():
    """Clean up test data"""
    
    db = get_firestore()
    
    user_id = "test_user_001"
    
    # Delete collections
    collections = ['users', 'customer_configs', 'portfolios', 'signals', 'trades']
    
    for collection in collections:
        docs = db.collection(collection).where('userId', '==', user_id).stream()
        for doc in docs:
            doc.reference.delete()
    
    # Delete user documents
    db.collection('users').document(user_id).delete()
    db.collection('customer_configs').document(user_id).delete()
    db.collection('portfolios').document(user_id).delete()
    
    logger.info(f"✅ Cleaned up test data for: {user_id}")


async def main():
    """Main setup function"""
    
    print("\n" + "="*70)
    print("SETTING UP TEST DATA")
    print("="*70)
    
    # Initialize Firebase
    initialize_firebase()
    
    # Setup
    await setup_system_config()
    user_id = await setup_test_user()
    
    print("\n" + "="*70)
    print("TEST DATA READY")
    print("="*70)
    print(f"\nTest User ID: {user_id}")
    print(f"Email: test@example.com")
    print(f"Initial Funds: ₹100,000")
    print(f"Trading Mode: paper")
    print("\n" + "="*70)


if __name__ == "__main__":
    asyncio.run(main())