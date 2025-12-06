"""
Backtesting Metrics Calculator
"""
import pandas as pd
import numpy as np
from typing import List, Dict


class MetricsCalculator:
    """Calculate various trading metrics from backtest results"""
    
    @staticmethod
    def calculate_all_metrics(
        trades: List[Dict],
        equity_curve: List[float],
        initial_capital: float
    ) -> Dict:
        """Calculate comprehensive backtest metrics"""
        
        if not trades:
            return MetricsCalculator._empty_metrics()
        
        closed_trades = [t for t in trades if 'exitPrice' in t]
        
        if not closed_trades:
            return MetricsCalculator._empty_metrics()
        
        # Basic metrics
        basic = MetricsCalculator.calculate_basic_metrics(closed_trades)
        
        # Risk metrics
        risk = MetricsCalculator.calculate_risk_metrics(equity_curve, initial_capital)
        
        # Performance metrics
        performance = MetricsCalculator.calculate_performance_metrics(
            closed_trades, initial_capital
        )
        
        # Combine all metrics
        return {**basic, **risk, **performance}
    
    @staticmethod
    def calculate_basic_metrics(trades: List[Dict]) -> Dict:
        """Calculate basic trade metrics"""
        
        winning_trades = [t for t in trades if t['pnl'] > 0]
        losing_trades = [t for t in trades if t['pnl'] <= 0]
        
        total_trades = len(trades)
        total_pnl = sum(t['pnl'] for t in trades)
        
        return {
            'totalTrades': total_trades,
            'winningTrades': len(winning_trades),
            'losingTrades': len(losing_trades),
            'winRate': (len(winning_trades) / total_trades * 100) if total_trades > 0 else 0,
            'totalPnL': total_pnl,
            'avgPnL': total_pnl / total_trades if total_trades > 0 else 0,
            'avgWinningTrade': (
                sum(t['pnl'] for t in winning_trades) / len(winning_trades)
                if winning_trades else 0
            ),
            'avgLosingTrade': (
                sum(t['pnl'] for t in losing_trades) / len(losing_trades)
                if losing_trades else 0
            ),
            'largestWin': max((t['pnl'] for t in trades), default=0),
            'largestLoss': min((t['pnl'] for t in trades), default=0),
        }
    
    @staticmethod
    def calculate_risk_metrics(equity_curve: List[float], initial_capital: float) -> Dict:
        """Calculate risk-related metrics"""
        
        if not equity_curve or len(equity_curve) < 2:
            return {
                'maxDrawdown': 0,
                'maxDrawdownPercent': 0,
                'sharpeRatio': 0,
                'sortinoRatio': 0,
                'calmarRatio': 0
            }
        
        equity_series = pd.Series(equity_curve)
        
        # Max Drawdown
        peak = equity_series.expanding(min_periods=1).max()
        drawdown = (equity_series - peak) / peak
        max_dd = drawdown.min()
        max_dd_amount = (equity_series - peak).min()
        
        # Returns
        returns = equity_series.pct_change().dropna()
        
        # Sharpe Ratio (annualized)
        if len(returns) > 0 and returns.std() > 0:
            sharpe = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe = 0
        
        # Sortino Ratio (uses downside deviation)
        downside_returns = returns[returns < 0]
        if len(downside_returns) > 0 and downside_returns.std() > 0:
            sortino = (returns.mean() / downside_returns.std()) * np.sqrt(252)
        else:
            sortino = 0
        
        # Calmar Ratio (return / max drawdown)
        total_return = (equity_curve[-1] - initial_capital) / initial_capital
        calmar = total_return / abs(max_dd) if max_dd != 0 else 0
        
        return {
            'maxDrawdown': abs(max_dd_amount),
            'maxDrawdownPercent': abs(max_dd * 100),
            'sharpeRatio': sharpe,
            'sortinoRatio': sortino,
            'calmarRatio': calmar
        }
    
    @staticmethod
    def calculate_performance_metrics(trades: List[Dict], initial_capital: float) -> Dict:
        """Calculate performance metrics"""
        
        if not trades:
            return {
                'totalPnLPercent': 0,
                'cagr': 0,
                'profitFactor': 0,
                'expectancy': 0,
                'averageHoldingTime': 0
            }
        
        total_pnl = sum(t['pnl'] for t in trades)
        final_capital = initial_capital + total_pnl
        
        # Total Return
        total_return_pct = (total_pnl / initial_capital) * 100
        
        # CAGR (assuming 1 year for simplicity - should calculate actual years)
        years = 1  # TODO: Calculate from first and last trade dates
        cagr = ((final_capital / initial_capital) ** (1 / years) - 1) * 100
        
        # Profit Factor
        winning_trades = [t for t in trades if t['pnl'] > 0]
        losing_trades = [t for t in trades if t['pnl'] <= 0]
        
        gross_profit = sum(t['pnl'] for t in winning_trades)
        gross_loss = abs(sum(t['pnl'] for t in losing_trades))
        
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # Expectancy
        win_rate = len(winning_trades) / len(trades) if trades else 0
        avg_win = gross_profit / len(winning_trades) if winning_trades else 0
        avg_loss = gross_loss / len(losing_trades) if losing_trades else 0
        
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
        
        # Average Holding Time
        holding_times = []
        for trade in trades:
            if 'entryTime' in trade and 'exitTime' in trade:
                entry = pd.Timestamp(trade['entryTime'])
                exit_time = pd.Timestamp(trade['exitTime'])
                holding_times.append((exit_time - entry).total_seconds() / 3600)  # hours
        
        avg_holding_time = sum(holding_times) / len(holding_times) if holding_times else 0
        
        return {
            'totalPnLPercent': total_return_pct,
            'cagr': cagr,
            'profitFactor': profit_factor,
            'expectancy': expectancy,
            'averageHoldingTimeHours': avg_holding_time
        }
    
    @staticmethod
    def _empty_metrics() -> Dict:
        """Return empty metrics structure"""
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
            'largestWin': 0,
            'largestLoss': 0,
            'maxDrawdown': 0,
            'maxDrawdownPercent': 0,
            'sharpeRatio': 0,
            'sortinoRatio': 0,
            'calmarRatio': 0,
            'cagr': 0,
            'profitFactor': 0,
            'expectancy': 0,
            'averageHoldingTimeHours': 0
        }