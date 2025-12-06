"""
Target Manager - Manage profit targets
"""
from typing import Optional
from datetime import datetime

from common.logging_utils import get_logger
from models.portfolio import Position

logger = get_logger(__name__)


class TargetManager:
    """Manage profit targets and exits"""
    
    def __init__(self):
        pass
    
    def check_target_hit(self, position: Position, current_price: float) -> bool:
        """
        Check if target has been hit
        
        Args:
            position: Position to check
            current_price: Current market price
        
        Returns:
            True if target hit, False otherwise
        """
        return current_price >= position.target
    
    def adjust_target(
        self,
        position: Position,
        new_target: float
    ) -> Position:
        """
        Manually adjust target
        
        Args:
            position: Position to adjust
            new_target: New target value
        
        Returns:
            Updated position
        """
        old_target = position.target
        position.target = new_target
        position.updatedAt = datetime.now()
        
        logger.info(
            f"Target adjusted for {position.ticker}: "
            f"₹{old_target:.2f} → ₹{new_target:.2f}"
        )
        
        return position
    
    def scale_target_up(
        self,
        position: Position,
        current_price: float,
        scale_percent: float = 10.0
    ) -> Optional[float]:
        """
        Scale target up if price is moving favorably
        
        Args:
            position: Position to scale
            current_price: Current market price
            scale_percent: Percentage to scale (default 10%)
        
        Returns:
            New target if scaled, None otherwise
        """
        # Only scale if price is above original target
        if current_price >= position.target:
            # Calculate new target (scale up by percentage)
            new_target = current_price * (1 + scale_percent / 100)
            
            logger.info(
                f"Scaling target up for {position.ticker}: "
                f"₹{position.target:.2f} → ₹{new_target:.2f}"
            )
            
            return new_target
        
        return None
    
    def calculate_profit_potential(self, position: Position) -> float:
        """
        Calculate potential profit if target is hit
        
        Returns:
            Profit amount in currency
        """
        profit_per_share = position.target - position.avgEntryPrice
        total_profit = profit_per_share * position.quantity
        
        return total_profit
    
    def calculate_profit_percent(self, position: Position) -> float:
        """
        Calculate potential profit percentage
        
        Returns:
            Profit as percentage of position value
        """
        profit_amount = self.calculate_profit_potential(position)
        profit_percent = (profit_amount / position.totalInvested) * 100
        
        return profit_percent
    
    def calculate_risk_reward_ratio(self, position: Position) -> float:
        """
        Calculate risk-reward ratio
        
        Returns:
            Risk-reward ratio
        """
        potential_profit = position.target - position.avgEntryPrice
        potential_loss = position.avgEntryPrice - position.stopLoss
        
        if potential_loss <= 0:
            return 0
        
        return potential_profit / potential_loss
    
    def should_partial_exit(
        self,
        position: Position,
        current_price: float,
        partial_exit_percent: float = 50.0
    ) -> Optional[int]:
        """
        Determine if partial exit should be taken
        
        Args:
            position: Position to check
            current_price: Current market price
            partial_exit_percent: Percentage to exit (default 50%)
        
        Returns:
            Quantity to sell if partial exit recommended, None otherwise
        """
        # Check if price has reached midpoint between entry and target
        midpoint = position.avgEntryPrice + (
            (position.target - position.avgEntryPrice) * 0.5
        )
        
        if current_price >= midpoint:
            partial_quantity = int(position.quantity * partial_exit_percent / 100)
            
            if partial_quantity > 0:
                logger.info(
                    f"Partial exit recommended for {position.ticker}: "
                    f"Sell {partial_quantity} shares (Current: ₹{current_price:.2f}, "
                    f"Midpoint: ₹{midpoint:.2f})"
                )
                return partial_quantity
        
        return None