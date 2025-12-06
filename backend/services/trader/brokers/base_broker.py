"""
Base Broker Interface
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional, List


class BaseBroker(ABC):
    """Abstract base class for all brokers"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    async def connect(self) -> bool:
        """Connect to broker API"""
        pass
    
    @abstractmethod
    async def place_order(
        self,
        ticker: str,
        direction: str,
        quantity: int,
        price: float
    ) -> Dict:
        """Place order"""
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> Dict:
        """Get order status"""
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order"""
        pass
    
    @abstractmethod
    async def get_positions(self) -> List:
        """Get current positions"""
        pass
    
    @abstractmethod
    async def get_holdings(self) -> List:
        """Get holdings"""
        pass
    
    @abstractmethod
    async def get_funds(self) -> Dict:
        """Get available funds"""
        pass
    
    @abstractmethod
    async def disconnect(self):
        """Disconnect from broker"""
        pass