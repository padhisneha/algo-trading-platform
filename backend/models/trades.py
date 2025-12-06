"""
Trade Models
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Literal


class TradeRequest(BaseModel):
    """Request to execute a trade"""
    signalId: str
    mode: Literal["auto", "manual", "paper"] = "paper"
    quantity: Optional[int] = None  # If None, calculate based on risk


class Trade(BaseModel):
    """Trade execution record"""
    tradeId: str
    userId: str
    ticker: str
    direction: Literal["buy", "sell"]
    quantity: int
    price: float
    totalAmount: float
    
    tradingMode: Literal["auto", "manual", "paper"]
    linkedSignalId: Optional[str] = None
    linkedPositionId: Optional[str] = None
    strategyUsed: Optional[str] = None
    
    broker: Literal["zerodha", "angel", "paper"]
    brokerOrderId: Optional[str] = None
    brokerStatus: Optional[Literal["pending", "complete", "rejected", "cancelled"]] = None
    
    status: Literal["success", "failed", "pending"]
    error: Optional[str] = None
    
    timestamp: datetime
    executedAt: Optional[datetime] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }