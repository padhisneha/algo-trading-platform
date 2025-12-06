"""
Risk Manager - Validate and manage trading risk
"""
from typing import Dict, Optional

from common.logging_utils import get_logger

logger = get_logger(__name__)


class RiskManager:
    """Manage trading risk and position sizing"""
    
    def __init__(self):
        pass
    
    def validate_trade(
        self,
        user_config: Dict,
        ticker: str,
        direction: str,
        quantity: int,
        price: float,
        current_positions: int = 0
    ) -> tuple[bool, Optional[str]]:
        """
        Validate if trade is within risk parameters
        
        Returns:
            (is_valid, error_message)
        """
        # Check max concurrent trades
        max_concurrent = user_config.get('maxConcurrentTrades', 5)
        if current_positions >= max_concurrent:
            return False, f"Maximum concurrent positions reached ({max_concurrent})"
        
        # Check max amount per trade
        trade_amount = quantity * price
        max_per_trade = user_config.get('maxPerTrade', 10000)
        
        if trade_amount > max_per_trade:
            return False, f"Trade amount (₹{trade_amount:,.2f}) exceeds max per trade (₹{max_per_trade:,.2f})"
        
        # Check available funds
        available_funds = user_config.get('availableFunds', 0)
        if trade_amount > available_funds:
            return False, f"Insufficient funds (Available: ₹{available_funds:,.2f}, Required: ₹{trade_amount:,.2f})"
        
        # Check max portfolio value
        max_portfolio = user_config.get('maxPortfolioValue', 100000)
        current_invested = user_config.get('currentInvested', 0)
        
        if current_invested + trade_amount > max_portfolio:
            return False, f"Would exceed max portfolio value (₹{max_portfolio:,.2f})"
        
        return True, None
    
    def calculate_position_size(
        self,
        entry_price: float,
        stop_loss: float,
        risk_amount: float
    ) -> int:
        """
        Calculate position size based on risk
        
        Args:
            entry_price: Entry price per share
            stop_loss: Stop loss price
            risk_amount: Amount willing to risk
        
        Returns:
            Number of shares
        """
        risk_per_share = abs(entry_price - stop_loss)
        
        if risk_per_share <= 0:
            logger.error("Invalid stop loss - cannot calculate position size")
            return 0
        
        quantity = int(risk_amount / risk_per_share)
        
        return max(quantity, 1)
    
    def calculate_risk_reward_ratio(
        self,
        entry_price: float,
        stop_loss: float,
        target: float
    ) -> float:
        """Calculate risk-reward ratio"""
        
        potential_profit = abs(target - entry_price)
        potential_loss = abs(entry_price - stop_loss)
        
        if potential_loss <= 0:
            return 0
        
        return potential_profit / potential_loss
    
    def check_risk_appetite(
        self,
        user_config: Dict,
        risk_score: int
    ) -> bool:
        """
        Check if trade matches user's risk appetite
        
        Args:
            user_config: User configuration
            risk_score: Signal risk score (0-100)
        
        Returns:
            True if acceptable, False otherwise
        """
        risk_appetite = user_config.get('riskAppetite', 'medium')
        
        # Risk thresholds
        thresholds = {
            'low': 40,      # Only take low risk trades (score < 40)
            'medium': 70,   # Take low-medium risk trades (score < 70)
            'high': 100     # Take any risk trades
        }
        
        max_risk = thresholds.get(risk_appetite, 70)
        
        return risk_score <= max_risk
    
    def calculate_portfolio_heat(
        self,
        positions: list,
        available_funds: float
    ) -> float:
        """
        Calculate portfolio heat (total risk as % of portfolio)
        
        Returns:
            Heat percentage
        """
        total_risk = 0
        
        for position in positions:
            risk_per_share = position['avgEntryPrice'] - position['stopLoss']
            position_risk = risk_per_share * position['quantity']
            total_risk += position_risk
        
        total_portfolio = available_funds + sum(
            p['avgEntryPrice'] * p['quantity'] for p in positions
        )
        
        if total_portfolio <= 0:
            return 0
        
        heat = (total_risk / total_portfolio) * 100
        
        return heat