"""
Position Tracker - Track and update individual positions
"""
from typing import Dict, Optional
from datetime import datetime

from common.firebase_client import get_firestore
from common.logging_utils import get_logger
from models.portfolio import Position
from services.data_fetcher.file_manager import DataFileManager

logger = get_logger(__name__)


class PositionTracker:
    """Track individual position performance"""
    
    def __init__(self):
        self.db = get_firestore()
        self.file_manager = DataFileManager()
    
    def get_position_status(self, user_id: str, position_id: str) -> Optional[Dict]:
        """
        Get detailed status of a position
        
        Returns:
            dict with position details and current status
        """
        try:
            doc = self.db.collection('portfolios').document(user_id)\
                .collection('positions').document(position_id).get()
            
            if not doc.exists:
                return None
            
            position = Position(**doc.to_dict())
            
            # Get latest market data
            data = self.file_manager.read_data(position.ticker, '1day')
            
            if data and data.get('data'):
                latest_candle = data['data'][-1]
                current_price = latest_candle['close']
                
                # Calculate metrics
                current_value = current_price * position.quantity
                unrealized_pnl = current_value - position.totalInvested
                unrealized_pnl_pct = (unrealized_pnl / position.totalInvested) * 100
                
                # Calculate distance to targets
                distance_to_sl = ((current_price - position.stopLoss) / current_price) * 100
                distance_to_target = ((position.target - current_price) / current_price) * 100
                
                return {
                    'position': position.dict(),
                    'currentPrice': current_price,
                    'currentValue': current_value,
                    'unrealizedPnL': unrealized_pnl,
                    'unrealizedPnLPercent': unrealized_pnl_pct,
                    'distanceToStopLoss': distance_to_sl,
                    'distanceToTarget': distance_to_target,
                    'status': self._get_position_health(distance_to_sl, distance_to_target)
                }
            
            return {'position': position.dict()}
            
        except Exception as e:
            logger.error(f"Error getting position status: {e}")
            return None
    
    def _get_position_health(self, distance_to_sl: float, distance_to_target: float) -> str:
        """
        Determine position health based on price action
        
        Returns:
            'healthy', 'warning', 'critical'
        """
        if distance_to_sl < 2:  # Less than 2% from stop loss
            return 'critical'
        elif distance_to_sl < 5:  # Less than 5% from stop loss
            return 'warning'
        elif distance_to_target < 5:  # Less than 5% from target
            return 'near_target'
        else:
            return 'healthy'
    
    def calculate_holding_period(self, position: Position) -> Dict:
        """Calculate how long position has been held"""
        now = datetime.now()
        holding_time = now - position.entryDate
        
        days = holding_time.days
        hours = holding_time.seconds // 3600
        
        return {
            'days': days,
            'hours': hours,
            'total_hours': days * 24 + hours
        }