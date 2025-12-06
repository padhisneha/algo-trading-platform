"""
Order Manager - Track and manage orders
"""
from typing import Dict, List, Optional
from datetime import datetime

from common.firebase_client import get_firestore
from common.logging_utils import get_logger

logger = get_logger(__name__)


class OrderManager:
    """Manage order lifecycle and status"""
    
    def __init__(self):
        self.db = get_firestore()
    
    def create_order_record(
        self,
        user_id: str,
        ticker: str,
        direction: str,
        quantity: int,
        price: float,
        order_type: str = "market"
    ) -> str:
        """
        Create order record in Firebase
        
        Returns:
            Order ID
        """
        import uuid
        
        order_id = str(uuid.uuid4())
        
        order = {
            'orderId': order_id,
            'userId': user_id,
            'ticker': ticker,
            'direction': direction,
            'quantity': quantity,
            'price': price,
            'orderType': order_type,
            'status': 'pending',
            'createdAt': datetime.now(),
            'updatedAt': datetime.now()
        }
        
        self.db.collection('orders').document(order_id).set(order)
        
        logger.info(f"Created order {order_id}: {direction} {quantity} {ticker}")
        
        return order_id
    
    def update_order_status(
        self,
        order_id: str,
        status: str,
        broker_order_id: Optional[str] = None,
        filled_price: Optional[float] = None
    ):
        """Update order status"""
        
        update_data = {
            'status': status,
            'updatedAt': datetime.now()
        }
        
        if broker_order_id:
            update_data['brokerOrderId'] = broker_order_id
        
        if filled_price:
            update_data['filledPrice'] = filled_price
            update_data['filledAt'] = datetime.now()
        
        self.db.collection('orders').document(order_id).update(update_data)
        
        logger.info(f"Updated order {order_id} status: {status}")
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order details"""
        
        doc = self.db.collection('orders').document(order_id).get()
        
        if doc.exists:
            return doc.to_dict()
        
        return None
    
    def get_user_orders(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """Get orders for a user"""
        
        query = self.db.collection('orders').where('userId', '==', user_id)
        
        if status:
            query = query.where('status', '==', status)
        
        query = query.order_by('createdAt', direction='DESCENDING').limit(limit)
        
        docs = query.stream()
        
        return [doc.to_dict() for doc in docs]
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order"""
        
        try:
            self.update_order_status(order_id, 'cancelled')
            logger.info(f"Cancelled order: {order_id}")
            return True
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return False