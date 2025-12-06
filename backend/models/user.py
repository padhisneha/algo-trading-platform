"""
User Models
"""
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, Literal, List


class BrokerConfig(BaseModel):
    """Broker configuration"""
    broker: Literal["zerodha", "angel"]
    apiKey: str
    apiSecret: str
    accessToken: Optional[str] = None
    isActive: bool = True


class UserPreferences(BaseModel):
    """User trading preferences"""
    tickers: List[str] = Field(default_factory=list)
    tradingMode: Literal["auto", "manual", "paper"] = "paper"
    riskAppetite: Literal["low", "medium", "high"] = "medium"
    maxAllocation: float = 100000
    maxAmountPerTrade: float = 10000
    availableFunds: float = 100000
    strategies: List[str] = Field(default_factory=list)
    maxConcurrentTrades: int = 5


class NotificationPreferences(BaseModel):
    """Notification preferences"""
    email: bool = True
    sms: bool = False
    push: bool = True
    signalAlerts: bool = True
    executionAlerts: bool = True


class User(BaseModel):
    """User model"""
    userId: str
    email: EmailStr
    name: str
    role: Literal["admin", "customer"]
    isActive: bool = True
    createdAt: datetime
    updatedAt: datetime
    lastLoginAt: Optional[datetime] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CustomerConfig(BaseModel):
    """Customer configuration"""
    userId: str
    preferences: UserPreferences
    brokers: Optional[dict] = None  # Dict of broker configs
    notifications: NotificationPreferences = NotificationPreferences()
    updatedAt: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }