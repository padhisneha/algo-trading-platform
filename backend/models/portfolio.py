"""
Portfolio Models
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Literal, Dict


class Position(BaseModel):
    """Open position"""
    positionId: str
    ticker: str
    
    quantity: int
    avgEntryPrice: float
    totalInvested: float
    entryDate: datetime
    
    linkedSignalId: Optional[str] = None
    strategyUsed: Optional[str] = None
    
    currentPrice: float
    currentValue: float
    unrealizedPnL: float
    unrealizedPnLPercent: float
    
    stopLoss: float
    target: float
    trailingStopLoss: bool = False
    
    status: Literal["open", "closed"]
    
    exitPrice: Optional[float] = None
    exitDate: Optional[datetime] = None
    exitReason: Optional[Literal["target", "stop_loss", "manual", "strategy_exit"]] = None
    realizedPnL: Optional[float] = None
    realizedPnLPercent: Optional[float] = None
    
    createdAt: datetime
    updatedAt: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Portfolio(BaseModel):
    """User portfolio summary"""
    userId: str
    
    totalInvested: float
    currentValue: float
    cashAvailable: float
    totalPnL: float
    totalPnLPercent: float
    
    openPositions: int
    closedTrades: int
    winRate: float
    
    lastUpdated: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }