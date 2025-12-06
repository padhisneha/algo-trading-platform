"""
Backtest Report Generator
"""
from typing import Dict, List
from datetime import datetime
import json


class ReportGenerator:
    """Generate backtest reports in various formats"""
    
    @staticmethod
    def generate_text_report(
        ticker: str,
        strategy: str,
        metrics: Dict,
        trades: List[Dict],
        initial_capital: float,
        final_capital: float
    ) -> str:
        """Generate text-based backtest report"""
        
        report = []
        report.append("=" * 80)
        report.append(f"BACKTEST REPORT: {ticker} - {strategy}")
        report.append("=" * 80)
        report.append("")
        
        # Summary
        report.append("SUMMARY")
        report.append("-" * 80)
        report.append(f"Initial Capital:  ₹{initial_capital:,.2f}")
        report.append(f"Final Capital:    ₹{final_capital:,.2f}")
        report.append(f"Total P&L:        ₹{metrics['totalPnL']:,.2f} ({metrics['totalPnLPercent']:.2f}%)")
        report.append(f"CAGR:             {metrics['cagr']:.2f}%")
        report.append("")
        
        # Trade Statistics
        report.append("TRADE STATISTICS")
        report.append("-" * 80)
        report.append(f"Total Trades:     {metrics['totalTrades']}")
        report.append(f"Winning Trades:   {metrics['winningTrades']}")
        report.append(f"Losing Trades:    {metrics['losingTrades']}")
        report.append(f"Win Rate:         {metrics['winRate']:.2f}%")
        report.append(f"Profit Factor:    {metrics['profitFactor']:.2f}")
        report.append("")
        
        # Performance Metrics
        report.append("PERFORMANCE")
        report.append("-" * 80)
        report.append(f"Average P&L:      ₹{metrics['avgPnL']:,.2f}")
        report.append(f"Average Win:      ₹{metrics['avgWinningTrade']:,.2f}")
        report.append(f"Average Loss:     ₹{metrics['avgLosingTrade']:,.2f}")
        report.append(f"Largest Win:      ₹{metrics.get('largestWin', 0):,.2f}")
        report.append(f"Largest Loss:     ₹{metrics.get('largestLoss', 0):,.2f}")
        report.append(f"Expectancy:       ₹{metrics.get('expectancy', 0):,.2f}")
        report.append("")
        
        # Risk Metrics
        report.append("RISK METRICS")
        report.append("-" * 80)
        report.append(f"Max Drawdown:     {metrics['maxDrawdownPercent']:.2f}% (₹{metrics['maxDrawdown']:,.2f})")
        report.append(f"Sharpe Ratio:     {metrics['sharpeRatio']:.2f}")
        report.append(f"Sortino Ratio:    {metrics.get('sortinoRatio', 0):.2f}")
        report.append(f"Calmar Ratio:     {metrics.get('calmarRatio', 0):.2f}")
        report.append("")
        
        # Recent Trades
        if trades:
            report.append("RECENT TRADES (Last 10)")
            report.append("-" * 80)
            recent_trades = trades[-10:]
            for i, trade in enumerate(recent_trades, 1):
                entry_time = trade.get('entryTime', 'N/A')
                exit_time = trade.get('exitTime', 'N/A')
                pnl = trade.get('pnl', 0)
                pnl_pct = trade.get('pnlPercent', 0)
                
                report.append(
                    f"{i}. Entry: {entry_time} @ ₹{trade['entryPrice']:.2f} | "
                    f"Exit: {exit_time} @ ₹{trade.get('exitPrice', 0):.2f} | "
                    f"P&L: ₹{pnl:,.2f} ({pnl_pct:.2f}%)"
                )
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    @staticmethod
    def generate_json_report(
        ticker: str,
        strategy: str,
        metrics: Dict,
        trades: List[Dict],
        initial_capital: float,
        final_capital: float,
        start_date: datetime,
        end_date: datetime
    ) -> str:
        """Generate JSON backtest report"""
        
        report = {
            'ticker': ticker,
            'strategy': strategy,
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'capital': {
                'initial': initial_capital,
                'final': final_capital,
                'pnl': metrics['totalPnL'],
                'pnlPercent': metrics['totalPnLPercent']
            },
            'metrics': metrics,
            'tradeCount': len(trades),
            'trades': trades
        }
        
        return json.dumps(report, indent=2, default=str)
    
    @staticmethod
    def generate_html_report(
        ticker: str,
        strategy: str,
        metrics: Dict,
        trades: List[Dict],
        initial_capital: float,
        final_capital: float
    ) -> str:
        """Generate HTML backtest report"""
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Backtest Report: {ticker} - {strategy}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        .metric {{ margin: 10px 0; }}
        .positive {{ color: green; }}
        .negative {{ color: red; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>Backtest Report: {ticker} - {strategy}</h1>
    
    <h2>Summary</h2>
    <div class="metric">Initial Capital: ₹{initial_capital:,.2f}</div>
    <div class="metric">Final Capital: ₹{final_capital:,.2f}</div>
    <div class="metric {'positive' if metrics['totalPnL'] >= 0 else 'negative'}">
        Total P&L: ₹{metrics['totalPnL']:,.2f} ({metrics['totalPnLPercent']:.2f}%)
    </div>
    
    <h2>Performance Metrics</h2>
    <div class="metric">Total Trades: {metrics['totalTrades']}</div>
    <div class="metric">Win Rate: {metrics['winRate']:.2f}%</div>
    <div class="metric">Profit Factor: {metrics['profitFactor']:.2f}</div>
    <div class="metric">Max Drawdown: {metrics['maxDrawdownPercent']:.2f}%</div>
    <div class="metric">Sharpe Ratio: {metrics['sharpeRatio']:.2f}</div>
    <div class="metric">CAGR: {metrics['cagr']:.2f}%</div>
    
    <h2>Trade History</h2>
    <table>
        <tr>
            <th>#</th>
            <th>Entry Time</th>
            <th>Entry Price</th>
            <th>Exit Time</th>
            <th>Exit Price</th>
            <th>P&L</th>
            <th>P&L %</th>
        </tr>
"""
        
        for i, trade in enumerate(trades[-20:], 1):  # Last 20 trades
            pnl = trade.get('pnl', 0)
            pnl_class = 'positive' if pnl >= 0 else 'negative'
            
            html += f"""
        <tr>
            <td>{i}</td>
            <td>{trade.get('entryTime', 'N/A')}</td>
            <td>₹{trade['entryPrice']:.2f}</td>
            <td>{trade.get('exitTime', 'N/A')}</td>
            <td>₹{trade.get('exitPrice', 0):.2f}</td>
            <td class="{pnl_class}">₹{pnl:,.2f}</td>
            <td class="{pnl_class}">{trade.get('pnlPercent', 0):.2f}%</td>
        </tr>
"""
        
        html += """
    </table>
</body>
</html>
"""
        
        return html