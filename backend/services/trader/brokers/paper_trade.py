"""
Paper Trading Broker - Simulated trading for testing
"""
from typing import Dict
import uuid
import asyncio

from common.logging_utils import get_logger

logger = get_logger(__name__)


class PaperTradeBroker:
    """Paper trading broker that simulates order execution"""
    
    def __init__(self):
        self.name = "paper"
        logger.info("✅ Paper Trading Broker initialized")
    
    async def place_order(
        self,
        ticker: str,
        direction: str,
        quantity: int,
        price: float
    ) -> Dict:
        """
        Simulate order placement
        
        Returns:
            dict with success status and order details
        """
        try:
            # Simulate network delay
            await asyncio.sleep(0.5)
            
            order_id = f"PAPER_{uuid.uuid4().hex[:8].upper()}"
            
            logger.info(
                f"📝 Paper Order: {direction.upper()} {quantity} shares of "
                f"{ticker} at ₹{price:.2f} (Order ID: {order_id})"
            )
            
            return {
                'success': True,
                'orderId': order_id,
                'broker': 'paper',
                'status': 'complete',
                'ticker': ticker,
                'direction': direction,
                'quantity': quantity,
                'price': price,
                'totalAmount': price * quantity
            }
            
        except Exception as e:
            logger.error(f"Paper trading error: {e}")
            return {
                'success': False,
                'error': str(e)
            }