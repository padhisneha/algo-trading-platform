"""
Stop Loss Manager - Advanced stop loss management
"""
from typing import Optional
from datetime import datetime

from common.logging_utils import get_logger
from models.portfolio import Position

logger = get_logger(__name__)


class StopLossManager:
    """Manage stop losses including trailing stops"""
    
    def __init__(self):
        pass
    
    def check_stop_loss_hit(self, position: Position, current_price: float) -> bool:
        """
        Check if stop loss has been hit
        
        Args:
            position: Position to check
            current_price: Current market price
        
        Returns:
            True if stop loss hit, False otherwise
        """
        return current_price <= position.stopLoss
    
    def update_trailing_stop(
        self,
        position: Position,
        current_price: float,
        trailing_percent: float = 2.0
    ) -> Optional[float]:
        """
        Update trailing stop loss
        
        Args:
            position: Position to update
            current_price: Current market price
            trailing_percent: Trailing percentage (default 2%)
        
        Returns:
            New stop loss value if updated, None otherwise
        """
        if not position.trailingStopLoss:
            return None
        
        # Calculate new stop loss based on trailing percentage
        new_stop_loss = current_price * (1 - trailing_percent / 100)
        
        # Only update if new stop loss is higher than current
        if new_stop_loss > position.stopLoss:
            old_stop_loss = position.stopLoss
            logger.info(
                f"Trailing stop updated for {position.ticker}: "
                f"₹{old_stop_loss:.2f} → ₹{new_stop_loss:.2f}"
            )
            return new_stop_loss
        
        return None
    
    def enable_trailing_stop(self, position: Position) -> Position:
        """Enable trailing stop for a position"""
        position.trailingStopLoss = True
        position.updatedAt = datetime.now()
        
        logger.info(f"Trailing stop enabled for {position.ticker}")
        
        return position
    
    def disable_trailing_stop(self, position: Position) -> Position:
        """Disable trailing stop for a position"""
        position.trailingStopLoss = False
        position.updatedAt = datetime.now()
        
        logger.info(f"Trailing stop disabled for {position.ticker}")
        
        return position
    
    def adjust_stop_loss(
        self,
        position: Position,
        new_stop_loss: float
    ) -> Position:
        """
        Manually adjust stop loss
        
        Args:
            position: Position to adjust
            new_stop_loss: New stop loss value
        
        Returns:
            Updated position
        """
        old_stop_loss = position.stopLoss
        position.stopLoss = new_stop_loss
        position.updatedAt = datetime.now()
        
        logger.info(
            f"Stop loss adjusted for {position.ticker}: "
            f"₹{old_stop_loss:.2f} → ₹{new_stop_loss:.2f}"
        )
        
        return position
    
    def calculate_risk_amount(self, position: Position) -> float:
        """
        Calculate risk amount (distance to stop loss)
        
        Returns:
            Risk amount in currency
        """
        risk_per_share = position.avgEntryPrice - position.stopLoss
        total_risk = risk_per_share * position.quantity
        
        return total_risk
    
    def calculate_risk_percent(self, position: Position) -> float:
        """
        Calculate risk percentage
        
        Returns:
            Risk as percentage of position value
        """
        risk_amount = self.calculate_risk_amount(position)
        risk_percent = (risk_amount / position.totalInvested) * 100
        
        return risk_percent