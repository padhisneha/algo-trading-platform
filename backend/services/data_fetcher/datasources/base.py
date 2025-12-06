"""
Abstract base class for data sources
"""
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List
import pandas as pd

from models.market_data import CandleData, MarketDataResponse
from common.logging_utils import get_logger

logger = get_logger(__name__)


class BaseDataSource(ABC):
    """Abstract base class for all data sources"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = get_logger(f"{__name__}.{name}")
    
    @abstractmethod
    async def fetch_historical(
        self,
        ticker: str,
        interval: str,
        start_date: datetime,
        end_date: datetime
    ) -> MarketDataResponse:
        """
        Fetch historical data from source
        Must be implemented by each data source
        """
        pass
    
    def _standardize_interval(self, interval: str) -> str:
        """
        Convert our interval format to source-specific format
        Override in subclass if needed
        """
        interval_map = {
            "15min": "15m",
            "1hr": "1h",
            "1day": "1d"
        }
        return interval_map.get(interval, interval)
    
    def _create_response(
        self,
        ticker: str,
        interval: str,
        df: pd.DataFrame
    ) -> MarketDataResponse:
        """
        Convert pandas DataFrame to MarketDataResponse
        Expected DataFrame columns: timestamp, open, high, low, close, volume
        """
        candles = []
        
        for _, row in df.iterrows():
            try:
                candle = CandleData(
                    timestamp=row['timestamp'],
                    open=float(row['open']),
                    high=float(row['high']),
                    low=float(row['low']),
                    close=float(row['close']),
                    volume=int(row['volume'])
                )
                candles.append(candle)
            except Exception as e:
                self.logger.warning(f"Skipping invalid row: {e}")
                continue
        
        return MarketDataResponse(
            ticker=ticker,
            interval=interval,
            data=candles,
            source=self.name,
            fetchedAt=datetime.now(),
            recordCount=len(candles)
        )
    
    def _validate_dataframe(self, df: pd.DataFrame) -> bool:
        """Validate that DataFrame has required columns"""
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        
        if df.empty:
            self.logger.error("DataFrame is empty")
            return False
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            self.logger.error(f"Missing columns: {missing_columns}")
            return False
        
        return True