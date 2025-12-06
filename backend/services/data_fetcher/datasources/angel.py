"""
AngelOne Data Source
"""
from datetime import datetime
import pandas as pd
from typing import Optional

from services.data_fetcher.datasources.base import BaseDataSource
from models.market_data import MarketDataResponse
from services.trader.brokers.angel import AngelOneBroker


class AngelOneDataSource(BaseDataSource):
    """AngelOne data source for market data"""
    
    def __init__(self, broker: AngelOneBroker):
        super().__init__("angelone")
        self.broker = broker
    
    async def fetch_historical(
        self,
        ticker: str,
        interval: str,
        start_date: datetime,
        end_date: datetime
    ) -> MarketDataResponse:
        """Fetch historical data from AngelOne"""
        
        self.logger.info(f"Fetching {ticker} from AngelOne")
        
        try:
            # Connect if needed
            if not self.broker.smart_api:
                await self.broker.connect()
            
            # Convert interval
            angel_interval = self._convert_interval(interval)
            
            # Get symbol token
            symbol_token = await self.broker._get_symbol_token(ticker)
            if not symbol_token:
                raise ValueError(f"Symbol token not found for {ticker}")
            
            # Fetch candle data
            # Note: SmartAPI historical data method
            candle_data = self.broker.smart_api.getCandleData({
                "exchange": "NSE",
                "symboltoken": symbol_token,
                "interval": angel_interval,
                "fromdate": start_date.strftime("%Y-%m-%d %H:%M"),
                "todate": end_date.strftime("%Y-%m-%d %H:%M")
            })
            
            if not candle_data['status']:
                raise ValueError(f"Failed to fetch data: {candle_data.get('message')}")
            
            # Convert to DataFrame
            data = candle_data['data']
            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            
            # Convert timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Validate
            if not self._validate_dataframe(df):
                raise ValueError("Invalid data format")
            
            # Create response
            response = self._create_response(ticker, interval, df)
            
            self.logger.info(f"✅ Fetched {response.recordCount} records from AngelOne")
            return response
            
        except Exception as e:
            self.logger.error(f"AngelOne fetch error: {e}")
            raise
    
    def _convert_interval(self, interval: str) -> str:
        """Convert interval to AngelOne format"""
        interval_map = {
            "15min": "FIFTEEN_MINUTE",
            "1hr": "ONE_HOUR",
            "1day": "ONE_DAY"
        }
        return interval_map.get(interval, "ONE_DAY")