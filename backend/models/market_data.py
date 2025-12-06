"""
Market Data Models
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Literal


class CandleData(BaseModel):
    """Single candlestick data point"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MarketDataResponse(BaseModel):
    """Market data response structure"""
    ticker: str
    interval: Literal["15min", "1hr", "1day"]
    data: List[CandleData]
    source: str
    fetchedAt: datetime
    recordCount: int
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DataFetchStatus(BaseModel):
    """Data fetch status for a ticker"""
    ticker: str
    interval: str
    status: Literal["success", "in_progress", "failed"]
    lastFetched: Optional[datetime] = None
    recordCount: int = 0
    startDate: Optional[datetime] = None
    endDate: Optional[datetime] = None
    error: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }