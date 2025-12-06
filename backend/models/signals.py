"""
Signal Models
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Literal


class SignalCreate(BaseModel):
    """Signal creation model"""
    userId: Optional[str] = None  # null for global signals
    ticker: str
    type: Literal["buy", "sell"]
    source: Literal["strategy", "dividend", "llm", "manual"]
    strategyId: Optional[str] = None
    timeframe: Literal["15min", "1hr", "1day"]
    price: float
    stopLoss: float
    target: float
    confidence: int = Field(ge=0, le=100)
    riskScore: int = Field(ge=0, le=100)
    indicators: Dict = Field(default_factory=dict)
    reasoning: str
    expiresAt: datetime


class Signal(SignalCreate):
    """Complete signal model"""
    signalId: str
    generatedAt: datetime
    status: Literal["pending", "executed", "expired", "rejected", "cancelled"] = "pending"
    executedAt: Optional[datetime] = None
    linkedTradeId: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }