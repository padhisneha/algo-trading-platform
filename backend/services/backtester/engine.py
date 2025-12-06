"""
Backtesting Engine
"""
import uuid
from datetime import datetime
from typing import Dict, Optional, List
import pandas as pd

from services.scanner.strategy_loader import StrategyLoader
from services.data_fetcher.file_manager import DataFileManager
from common.firebase_client import get_firestore
from common.logging_utils import get_logger

logger = get_logger(__name__)


class BacktestEngine:
    """Run strategy backtests on historical data"""
    
    def __init__(self):
        self.strategy_loader = StrategyLoader()
        self.file_manager = DataFileManager()
        self.db = get_firestore()
    
    def run_backtest(
        self,
        backtest_id: str,
        ticker: str,
        strategy_name: str,
        interval: str,
        start_date: datetime,
        end_date: datetime,
        initial_capital: float,
        strategy_config: Optional[Dict],
        user_id: str
    ) -> Dict:
        """Run backtest and save results"""
        
        try:
            logger.info(
                f"Running backtest: {ticker} with {strategy_name} "
                f"from {start_date.date()} to {end_date.date()}"
            )
            
            # Update status to running
            self._update_backtest_status(backtest_id, "running", ticker, strategy_name, interval, start_date, end_date, initial_capital, user_id)
            
            # Get strategy
            strategy = self.strategy_loader.get_strategy(strategy_name)
            if not strategy:
                raise ValueError(f"Strategy not found: {strategy_name}")
            
            # Apply custom config if provided
            if strategy_config:
                strategy.config.update(strategy_config)
            
            # Load historical data
            data = self.file_manager.read_data(ticker, interval)
            if not data or not data.get('data'):
                raise ValueError(f"No data found for {ticker} {interval}")
            
            # Convert to DataFrame
            df = pd.DataFrame(data['data'])
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by date range
            df = df[(df['timestamp'] >= start_date) & (df['timestamp'] <= end_date)]
            
            if df.empty:
                raise ValueError("No data in specified date range")
            
            # Run backtest simulation
            results = self._simulate_trading(
                df=df,
                strategy=strategy,
                ticker=ticker,
                interval=interval,
                initial_capital=initial_capital
            )
            
            # Calculate metrics
            metrics = self._calculate_metrics(results, initial_capital)
            
            # Save results
            self._save_backtest_result(
                backtest_id=backtest_id,
                ticker=ticker,
                strategy_name=strategy_name,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                initial_capital=initial_capital,
                final_capital=results['final_capital'],
                trades=results['trades'],
                metrics=metrics,
                user_id=user_id
            )
            
            logger.info(f"✅ Backtest completed: {backtest_id}")
            
            return {
                'backtestId': backtest_id,
                'results': metrics,
                'trades': results['trades']
            }
            
        except Exception as e:
            logger.error(f"Backtest failed: {e}")
            self._update_backtest_status(backtest_id, "failed", ticker, strategy_name, interval, start_date, end_date, initial_capital, user_id, error=str(e))
            raise
    
    def _simulate_trading(
        self,
        df: pd.DataFrame,
        strategy,
        ticker: str,
        interval: str,
        initial_capital: float
    ) -> Dict:
        """Simulate trading with the strategy"""
        
        cash = initial_capital
        position = 0
        position_entry_price = 0
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(len(df)):
            current_df = df.iloc[:i+1]
            current_price = current_df.iloc[-1]['close']
            
            # Check exit conditions if in position
            if position > 0 and trades:
                last_trade = trades[-1]
                
                # Check stop loss
                if current_price <= last_trade['stopLoss']:
                    pnl = (current_price - position_entry_price) * position
                    cash += current_price * position
                    
                    trades[-1].update({
                        'exitPrice': current_price,
                        'exitTime': current_df.iloc[-1]['timestamp'],
                        'pnl': pnl,
                        'pnlPercent': (pnl / (position_entry_price * position)) * 100,
                        'exitReason': 'stop_loss'
                    })
                    
                    position = 0
                    position_entry_price = 0
                
                # Check target
                elif current_price >= last_trade['target']:
                    pnl = (current_price - position_entry_price) * position
                    cash += current_price * position
                    
                    trades[-1].update({
                        'exitPrice': current_price,
                        'exitTime': current_df.iloc[-1]['timestamp'],
                        'pnl': pnl,
                        'pnlPercent': (pnl / (position_entry_price * position)) * 100,
                        'exitReason': 'target'
                    })
                    
                    position = 0
                    position_entry_price = 0
            
            # Generate signal
            if position == 0:
                signal = strategy.analyze(current_df, ticker, interval)
                
                if signal and signal['type'] == 'buy':
                    # Calculate position size (use 10% of capital)
                    position_value = cash * 0.1
                    quantity = int(position_value / signal['price'])
                    
                    if quantity > 0:
                        cost = signal['price'] * quantity
                        if cost <= cash:
                            position = quantity
                            position_entry_price = signal['price']
                            cash -= cost
                            
                            trades.append({
                                'entryPrice': signal['price'],
                                'entryTime': current_df.iloc[-1]['timestamp'],
                                'quantity': quantity,
                                'stopLoss': signal['stopLoss'],
                                'target': signal['target'],
                                'strategy': strategy.name,
                            })
            
            # Update equity curve
            portfolio_value = cash + (position * current_price if position > 0 else 0)
            equity_curve.append(portfolio_value)
        
        # Close any remaining position
        if position > 0:
            final_price = df.iloc[-1]['close']
            pnl = (final_price - position_entry_price) * position
            cash += final_price * position
            
            if trades:
                trades[-1].update({
                    'exitPrice': final_price,
                    'exitTime': df.iloc[-1]['timestamp'],
                    'pnl': pnl,
                    'pnlPercent': (pnl / (position_entry_price * position)) * 100,
                    'exitReason': 'end_of_period'
                })
        
        return {
            'trades': trades,
            'equity_curve': equity_curve,
            'final_capital': cash
        }
    
    def _calculate_metrics(self, results: Dict, initial_capital: float) -> Dict:
        """Calculate backtest metrics"""
        
        trades = [t for t in results['trades'] if 'exitPrice' in t]
        
        if not trades:
            return {
                'totalTrades': 0,
                'winningTrades': 0,
                'losingTrades': 0,
                'winRate': 0,
                'totalPnL': 0,
                'totalPnLPercent': 0,
                'avgPnL': 0,
                'avgWinningTrade': 0,
                'avgLosingTrade': 0,
                'maxDrawdown': 0,
                'sharpeRatio': 0,
                'cagr': 0,
                'profitFactor': 0
            }
        
        winning_trades = [t for t in trades if t['pnl'] > 0]
        losing_trades = [t for t in trades if t['pnl'] <= 0]
        
        total_pnl = sum(t['pnl'] for t in trades)
        total_pnl_pct = (total_pnl / initial_capital) * 100
        
        # Win rate
        win_rate = (len(winning_trades) / len(trades)) * 100 if trades else 0
        
        # Average P&L
        avg_pnl = total_pnl / len(trades)
        avg_winning = sum(t['pnl'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
        avg_losing = sum(t['pnl'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
        
        # Max drawdown
        equity_curve = results['equity_curve']
        peak = initial_capital
        max_dd = 0
        
        for value in equity_curve:
            if value > peak:
                peak = value
            dd = ((peak - value) / peak) * 100
            max_dd = max(max_dd, dd)
        
        # Profit factor
        gross_profit = sum(t['pnl'] for t in winning_trades)
        gross_loss = abs(sum(t['pnl'] for t in losing_trades))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # CAGR (simplified)
        final_capital = results['final_capital']
        cagr = ((final_capital / initial_capital) ** (1/1) - 1) * 100  # Assuming 1 year
        
        # Sharpe ratio (simplified)
        returns = pd.Series(equity_curve).pct_change().dropna()
        sharpe = (returns.mean() / returns.std()) * (252 ** 0.5) if len(returns) > 0 and returns.std() > 0 else 0
        
        return {
            'totalTrades': len(trades),
            'winningTrades': len(winning_trades),
            'losingTrades': len(losing_trades),
            'winRate': round(win_rate, 2),
            'totalPnL': round(total_pnl, 2),
            'totalPnLPercent': round(total_pnl_pct, 2),
            'avgPnL': round(avg_pnl, 2),
            'avgWinningTrade': round(avg_winning, 2),
            'avgLosingTrade': round(avg_losing, 2),
            'maxDrawdown': round(max_dd, 2),
            'sharpeRatio': round(sharpe, 2),
            'cagr': round(cagr, 2),
            'profitFactor': round(profit_factor, 2)
        }
    
    def _save_backtest_result(
        self,
        backtest_id: str,
        ticker: str,
        strategy_name: str,
        interval: str,
        start_date: datetime,
        end_date: datetime,
        initial_capital: float,
        final_capital: float,
        trades: List[Dict],
        metrics: Dict,
        user_id: str
    ):
        """Save backtest results to Firebase"""
        
        try:
            result = {
                'backtestId': backtest_id,
                'userId': user_id,
                'ticker': ticker,
                'strategyId': strategy_name,
                'interval': interval,
                'startDate': start_date,
                'endDate': end_date,
                'initialCapital': initial_capital,
                'finalCapital': final_capital,
                'results': metrics,
                'trades': trades,
                'status': 'completed',
                'executedAt': datetime.now(),
                'executionTimeMs': 0
            }
            
            self.db.collection('backtests').document(backtest_id).set(result)
            
            logger.debug(f"Saved backtest result: {backtest_id}")
            
        except Exception as e:
            logger.error(f"Error saving backtest result: {e}")
    
    def _update_backtest_status(
        self,
        backtest_id: str,
        status: str,
        ticker: str,
        strategy_name: str,
        interval: str,
        start_date: datetime,
        end_date: datetime,
        initial_capital: float,
        user_id: str,
        error: Optional[str] = None
    ):
        """Update backtest status"""
        
        try:
            data = {
                'backtestId': backtest_id,
                'userId': user_id,
                'ticker': ticker,
                'strategyId': strategy_name,
                'interval': interval,
                'startDate': start_date,
                'endDate': end_date,
                'initialCapital': initial_capital,
                'status': status,
                'executedAt': datetime.now()
            }
            
            if error:
                data['error'] = error
            
            self.db.collection('backtests').document(backtest_id).set(data, merge=True)
            
        except Exception as e:
            logger.error(f"Error updating backtest status: {e}")