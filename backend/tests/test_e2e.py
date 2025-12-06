"""
End-to-End Test - Complete Trading Workflow
"""
import asyncio
import time
from datetime import datetime

from common.firebase_client import initialize_firebase
from common.logging_utils import setup_logging, get_logger
from services.data_fetcher.service import DataFetcherService
from services.scanner.engine import ScannerEngine
from services.trader.engine import TradingEngine
from services.portfolio_manager.engine import PortfolioManager

setup_logging()
logger = get_logger(__name__)


async def run_e2e_test():
    """Run complete end-to-end trading workflow"""
    
    test_user_id = "test_user_001"
    
    print("\n" + "="*70)
    print("END-TO-END TEST: COMPLETE TRADING WORKFLOW")
    print("="*70)
    print(f"User: {test_user_id}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70 + "\n")
    
    # Step 1: Fetch Market Data
    print("STEP 1: Fetching Market Data")
    print("-"*70)
    
    data_service = DataFetcherService(use_mock=True)
    
    tickers = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK']
    for ticker in tickers:
        await data_service.fetch_ticker_data(ticker, '1day', 30)
        print(f"  ✅ Fetched data for {ticker}")
    
    print("\n")
    
    # Step 2: Run Strategy Scans
    print("STEP 2: Running Strategy Scans")
    print("-"*70)
    
    scanner = ScannerEngine()
    signals = scanner.scan_all_tickers('1day', ['ma_crossover', 'rsi_strategy'])
    
    print(f"  ✅ Generated {len(signals)} signals")
    
    buy_signals = [s for s in signals if s.type == 'buy']
    print(f"  📈 Buy signals: {len(buy_signals)}")
    
    if buy_signals:
        for signal in buy_signals[:3]:  # Show first 3
            print(f"     • {signal.ticker}: ₹{signal.price:.2f} (Confidence: {signal.confidence}%)")
    
    print("\n")
    
    # Step 3: Execute Trades
    print("STEP 3: Executing Trades (Paper Trading)")
    print("-"*70)
    
    trading_engine = TradingEngine()
    executed_trades = []
    
    for signal in buy_signals[:2]:  # Execute first 2 buy signals
        trade = await trading_engine.execute_signal(
            signal_id=signal.signalId,
            user_id=test_user_id,
            mode='paper'
        )
        
        if trade:
            executed_trades.append(trade)
            print(f"  ✅ Executed: {trade.direction.upper()} {trade.quantity} {trade.ticker} @ ₹{trade.price:.2f}")
    
    print(f"\n  Total trades executed: {len(executed_trades)}")
    print("\n")
    
    # Step 4: Check Portfolio
    print("STEP 4: Checking Portfolio")
    print("-"*70)
    
    portfolio_manager = PortfolioManager()
    portfolio = portfolio_manager.get_user_portfolio(test_user_id)
    
    if portfolio:
        print(f"  💰 Cash Available: ₹{portfolio.cashAvailable:,.2f}")
        print(f"  📊 Total Invested: ₹{portfolio.totalInvested:,.2f}")
        print(f"  📈 Current Value:  ₹{portfolio.currentValue:,.2f}")
        print(f"  💵 Total P&L:      ₹{portfolio.totalPnL:,.2f} ({portfolio.totalPnLPercent:.2f}%)")
        print(f"  📌 Open Positions: {portfolio.openPositions}")
    
    print("\n")
    
    # Step 5: Monitor Positions
    print("STEP 5: Monitoring Positions")
    print("-"*70)
    
    positions = portfolio_manager.get_open_positions(test_user_id)
    
    if positions:
        for pos in positions:
            # Update prices
            pos = portfolio_manager.update_position_prices(pos)
            
            print(f"  📍 {pos.ticker}")
            print(f"     Entry: ₹{pos.avgEntryPrice:.2f} | Current: ₹{pos.currentPrice:.2f}")
            print(f"     P&L: ₹{pos.unrealizedPnL:,.2f} ({pos.unrealizedPnLPercent:.2f}%)")
            print(f"     SL: ₹{pos.stopLoss:.2f} | Target: ₹{pos.target:.2f}")
            
            # Check exit conditions
            exit_reason = portfolio_manager.check_exit_conditions(pos)
            if exit_reason:
                print(f"     ⚠️  Exit condition: {exit_reason}")
    else:
        print("  No open positions")
    
    print("\n")
    
    # Step 6: Final Summary
    print("="*70)
    print("TEST COMPLETE")
    print("="*70)
    print(f"✅ Market data fetched for {len(tickers)} tickers")
    print(f"✅ Generated {len(signals)} trading signals")
    print(f"✅ Executed {len(executed_trades)} trades")
    print(f"✅ Monitoring {len(positions)} open positions")
    print("="*70 + "\n")


async def main():
    """Main function"""
    
    # Initialize
    initialize_firebase()
    
    # Run test
    await run_e2e_test()


if __name__ == "__main__":
    asyncio.run(main())