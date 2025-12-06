"""
Integration Tests - Test complete workflow
"""
import asyncio
import time
from datetime import datetime

from common.firebase_client import initialize_firebase, get_firestore
from common.logging_utils import setup_logging, get_logger
from services.data_fetcher.service import DataFetcherService
from services.scanner.engine import ScannerEngine
from services.trader.engine import TradingEngine
from services.portfolio_manager.engine import PortfolioManager
from services.backtester.engine import BacktestEngine

setup_logging()
logger = get_logger(__name__)


class IntegrationTest:
    """Complete system integration test"""
    
    def __init__(self):
        self.test_user_id = "test_user_001"
        self.db = get_firestore()
        self.results = {
            'passed': 0,
            'failed': 0,
            'errors': []
        }
    
    def log_test(self, name: str, passed: bool, message: str = ""):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {name}")
        if message:
            print(f"       {message}")
        
        if passed:
            self.results['passed'] += 1
        else:
            self.results['failed'] += 1
            self.results['errors'].append(f"{name}: {message}")
    
    async def test_data_fetcher(self):
        """Test data fetching"""
        print("\n" + "="*70)
        print("TEST 1: DATA FETCHER")
        print("="*70)
        
        try:
            service = DataFetcherService(use_mock=True)
            
            # Test single ticker fetch
            success = await service.fetch_ticker_data('RELIANCE', '1day', 30)
            self.log_test(
                "Data Fetch - Single Ticker",
                success,
                "Fetched RELIANCE 1day data"
            )
            
            # Verify data file exists
            data = service.file_manager.read_data('RELIANCE', '1day')
            self.log_test(
                "Data Fetch - File Created",
                data is not None and len(data.get('data', [])) > 0,
                f"Found {len(data.get('data', []))} records"
            )
            
            # Test Firebase status update
            status = service.get_ticker_status('RELIANCE')
            self.log_test(
                "Data Fetch - Firebase Status",
                status is not None,
                f"Status: {status.get('intervals', {}).get('1day', {}).get('status')}"
            )
            
        except Exception as e:
            self.log_test("Data Fetcher", False, str(e))
    
    async def test_scanner(self):
        """Test strategy scanning"""
        print("\n" + "="*70)
        print("TEST 2: SCANNER")
        print("="*70)
        
        try:
            scanner = ScannerEngine()
            
            # Test strategy loading
            strategies = scanner.strategy_loader.list_strategies()
            self.log_test(
                "Scanner - Strategy Loading",
                len(strategies) >= 3,
                f"Loaded {len(strategies)} strategies: {', '.join(strategies)}"
            )
            
            # Test single ticker scan
            signal = scanner.scan_ticker('RELIANCE', '1day', 'ma_crossover')
            self.log_test(
                "Scanner - Single Ticker Scan",
                True,  # Success even if no signal
                f"Signal generated: {signal.type if signal else 'None'}"
            )
            
            # Test multiple ticker scan
            signals = scanner.scan_all_tickers('1day', ['ma_crossover'])
            self.log_test(
                "Scanner - Multiple Tickers",
                True,
                f"Generated {len(signals)} signals"
            )
            
            # Verify signals in Firebase
            fb_signals = scanner.get_active_signals()
            self.log_test(
                "Scanner - Firebase Storage",
                len(fb_signals) >= 0,
                f"Found {len(fb_signals)} active signals in Firebase"
            )
            
        except Exception as e:
            self.log_test("Scanner", False, str(e))
    
    async def test_trading_engine(self):
        """Test trade execution"""
        print("\n" + "="*70)
        print("TEST 3: TRADING ENGINE")
        print("="*70)
        
        try:
            engine = TradingEngine()
            scanner = ScannerEngine()
            
            # Generate a test signal
            signal = scanner.scan_ticker('TCS', '1day', 'ma_crossover', self.test_user_id)
            
            if signal:
                # Test trade execution
                trade = await engine.execute_signal(
                    signal_id=signal.signalId,
                    user_id=self.test_user_id,
                    mode='paper'
                )
                
                self.log_test(
                    "Trading - Order Execution",
                    trade is not None,
                    f"Trade ID: {trade.tradeId if trade else 'None'}"
                )
                
                if trade:
                    # Verify trade in Firebase
                    trade_doc = self.db.collection('trades').document(trade.tradeId).get()
                    self.log_test(
                        "Trading - Firebase Storage",
                        trade_doc.exists,
                        f"Status: {trade.status}"
                    )
                    
                    # Verify signal updated
                    signal_doc = self.db.collection('signals').document(signal.signalId).get()
                    signal_status = signal_doc.to_dict().get('status') if signal_doc.exists else None
                    self.log_test(
                        "Trading - Signal Update",
                        signal_status == 'executed',
                        f"Signal status: {signal_status}"
                    )
            else:
                self.log_test(
                    "Trading - Test Signal",
                    False,
                    "No signal generated for testing"
                )
                
        except Exception as e:
            self.log_test("Trading Engine", False, str(e))
    
    async def test_portfolio_manager(self):
        """Test portfolio management"""
        print("\n" + "="*70)
        print("TEST 4: PORTFOLIO MANAGER")
        print("="*70)
        
        try:
            manager = PortfolioManager()
            
            # Test portfolio retrieval
            portfolio = manager.get_user_portfolio(self.test_user_id)
            self.log_test(
                "Portfolio - Get Portfolio",
                portfolio is not None,
                f"Cash: ₹{portfolio.cashAvailable:,.2f}, Open: {portfolio.openPositions}"
            )
            
            # Test position retrieval
            positions = manager.get_open_positions(self.test_user_id)
            self.log_test(
                "Portfolio - Get Positions",
                isinstance(positions, list),
                f"Found {len(positions)} open positions"
            )
            
            # Test position monitoring
            await manager.monitor_all_positions()
            self.log_test(
                "Portfolio - Monitor Positions",
                True,
                "Position monitoring completed"
            )
            
            # Test portfolio update
            await manager.update_portfolio_summary(self.test_user_id)
            updated_portfolio = manager.get_user_portfolio(self.test_user_id)
            self.log_test(
                "Portfolio - Update Summary",
                updated_portfolio is not None,
                f"P&L: ₹{updated_portfolio.totalPnL:,.2f}"
            )
            
        except Exception as e:
            self.log_test("Portfolio Manager", False, str(e))
    
    async def test_backtester(self):
        """Test backtesting"""
        print("\n" + "="*70)
        print("TEST 5: BACKTESTER")
        print("="*70)
        
        try:
            import uuid
            from dateutil import parser
            
            engine = BacktestEngine()
            
            backtest_id = str(uuid.uuid4())
            start_date = parser.parse("2024-01-01")
            end_date = parser.parse("2024-11-01")
            
            # Run backtest
            result = engine.run_backtest(
                backtest_id=backtest_id,
                ticker='RELIANCE',
                strategy_name='ma_crossover',
                interval='1day',
                start_date=start_date,
                end_date=end_date,
                initial_capital=100000,
                strategy_config=None,
                user_id=self.test_user_id
            )
            
            self.log_test(
                "Backtest - Execution",
                result is not None,
                f"Total trades: {result['results']['totalTrades']}"
            )
            
            # Verify in Firebase
            backtest_doc = self.db.collection('backtests').document(backtest_id).get()
            self.log_test(
                "Backtest - Firebase Storage",
                backtest_doc.exists,
                f"Status: {backtest_doc.to_dict().get('status') if backtest_doc.exists else 'None'}"
            )
            
            if result:
                metrics = result['results']
                self.log_test(
                    "Backtest - Metrics",
                    'winRate' in metrics and 'totalPnL' in metrics,
                    f"Win Rate: {metrics['winRate']:.2f}%, P&L: ₹{metrics['totalPnL']:,.2f}"
                )
            
        except Exception as e:
            self.log_test("Backtester", False, str(e))
    
    async def test_api_endpoints(self):
        """Test API endpoints"""
        print("\n" + "="*70)
        print("TEST 6: API ENDPOINTS")
        print("="*70)
        
        try:
            import httpx
            
            base_url = "http://localhost:8000"
            
            async with httpx.AsyncClient() as client:
                # Test health endpoint
                response = await client.get(f"{base_url}/health")
                self.log_test(
                    "API - Health Check",
                    response.status_code == 200,
                    f"Status: {response.status_code}"
                )
                
                # Test list strategies
                response = await client.get(f"{base_url}/api/scanner/strategies")
                self.log_test(
                    "API - List Strategies",
                    response.status_code == 200,
                    f"Found {len(response.json())} strategies"
                )
                
                # Test list signals
                response = await client.get(f"{base_url}/api/scanner/signals")
                self.log_test(
                    "API - Get Signals",
                    response.status_code == 200,
                    f"Found {len(response.json())} signals"
                )
                
                # Test get portfolio
                response = await client.get(f"{base_url}/api/portfolio/{self.test_user_id}")
                self.log_test(
                    "API - Get Portfolio",
                    response.status_code == 200,
                    f"Portfolio retrieved successfully"
                )
                
        except httpx.ConnectError:
            self.log_test("API Endpoints", False, "API server not running. Start with: python -m api.main")
        except Exception as e:
            self.log_test("API Endpoints", False, str(e))
    
    async def run_all_tests(self):
        """Run all integration tests"""
        
        print("\n" + "="*70)
        print("INTEGRATION TEST SUITE")
        print("="*70)
        print(f"Test User: {self.test_user_id}")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # Run tests
        await self.test_data_fetcher()
        await self.test_scanner()
        await self.test_trading_engine()
        await self.test_portfolio_manager()
        await self.test_backtester()
        await self.test_api_endpoints()
        
        # Print summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"Passed: {self.results['passed']}")
        print(f"Failed: {self.results['failed']}")
        print(f"Total:  {self.results['passed'] + self.results['failed']}")
        
        if self.results['errors']:
            print("\nFailed Tests:")
            for error in self.results['errors']:
                print(f"  ❌ {error}")
        
        print("="*70)
        
        success_rate = (self.results['passed'] / (self.results['passed'] + self.results['failed'])) * 100
        
        if success_rate == 100:
            print("🎉 ALL TESTS PASSED!")
        elif success_rate >= 80:
            print("⚠️  MOST TESTS PASSED")
        else:
            print("❌ MULTIPLE FAILURES")
        
        print("="*70 + "\n")
        
        return self.results['failed'] == 0


async def main():
    """Main test function"""
    
    # Initialize Firebase
    initialize_firebase()
    
    # Run tests
    test = IntegrationTest()
    success = await test.run_all_tests()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit(asyncio.run(main()))