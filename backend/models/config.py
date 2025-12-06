"""
System Configuration Models
"""
from pydantic import BaseModel
from typing import List, Dict, Optional


class DataSourceConfig(BaseModel):
    """Data source configuration"""
    primary: str
    fallbacks: List[str] = []
    rateLimits: Dict[str, Dict[str, int]] = {}


class TradingHoursConfig(BaseModel):
    """Trading hours configuration"""
    marketOpen: str = "09:15"
    marketClose: str = "15:30"
    timezone: str = "Asia/Kolkata"
    holidays: List[str] = []


class SchedulesConfig(BaseModel):
    """Job schedules configuration"""
    dataFetch15min: str = "*/15 9-15 * * 1-5"
    dataFetch1hr: str = "0 9-15 * * 1-5"
    dataFetchDaily: str = "30 15 * * 1-5"
    strategyScan: str = "*/30 9-15 * * 1-5"
    positionMonitor: str = "*/2 9-15 * * 1-5"
    dividendScan: str = "0 8 * * *"


class FeaturesConfig(BaseModel):
    """Feature flags"""
    autoTrading: bool = True
    paperTrading: bool = True
    llmInsights: bool = True
    dividendScanning: bool = True


class SystemConfig(BaseModel):
    """System configuration"""
    dataSources: DataSourceConfig
    globalTickers: List[str] = []
    enabledStrategies: List[str] = []
    tradingHours: TradingHoursConfig
    schedules: SchedulesConfig
    features: FeaturesConfig
    maintenanceMode: bool = False
    version: str = "1.0.0"