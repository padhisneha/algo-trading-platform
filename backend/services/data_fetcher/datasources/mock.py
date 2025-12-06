"""
Mock data source for testing/development
Generates realistic-looking random market data
"""
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from services.data_fetcher.datasources.base import BaseDataSource
from models.market_data import MarketDataResponse


class MockDataSource(BaseDataSource):
    """Mock data source that generates random but realistic market data"""
    
    def __init__(self):
        super().__init__("mock")
        
        # Base prices for different tickers (for consistency)
        self.base_prices = {}
        
        # Set random seed for reproducibility (optional)
        np.random.seed(42)
    
    async def fetch_historical(
        self,
        ticker: str,
        interval: str,
        start_date: datetime,
        end_date: datetime
    ) -> MarketDataResponse:
        """Generate mock historical data"""
        
        self.logger.info(f"Generating mock data for {ticker} {interval} from {start_date.date()} to {end_date.date()}")
        
        # Generate date range based on interval
        timestamps = self._generate_timestamps(start_date, end_date, interval)
        
        if len(timestamps) == 0:
            self.logger.warning(f"No timestamps generated for {ticker}")
            return MarketDataResponse(
                ticker=ticker,
                interval=interval,
                data=[],
                source=self.name,
                fetchedAt=datetime.now(),
                recordCount=0
            )
        
        # Generate OHLCV data
        df = self._generate_ohlcv_data(ticker, timestamps)
        
        # Validate
        if not self._validate_dataframe(df):
            raise ValueError("Generated invalid mock data")
        
        # Create response
        response = self._create_response(ticker, interval, df)
        self.logger.info(f"✅ Generated {response.recordCount} mock records for {ticker}")
        
        return response
    
    def _generate_timestamps(self, start_date: datetime, end_date: datetime, interval: str) -> pd.DatetimeIndex:
        """Generate timestamps based on interval"""
        
        # Map interval to pandas frequency
        freq_map = {
            "15min": "15T",  # 15 minutes
            "1hr": "1H",     # 1 hour
            "1day": "1D"     # 1 day
        }
        
        freq = freq_map.get(interval, "1D")
        
        # Generate timestamps
        if interval == "1day":
            # Business days only
            timestamps = pd.bdate_range(start=start_date, end=end_date, freq='B')
        else:
            # Generate all timestamps, then filter for market hours
            all_timestamps = pd.date_range(start=start_date, end=end_date, freq=freq)
            
            # Filter for market hours (9:15 AM to 3:30 PM IST, Monday-Friday)
            timestamps = all_timestamps[
                (all_timestamps.weekday < 5) &  # Monday to Friday
                (all_timestamps.hour >= 9) &
                (all_timestamps.hour < 15) |
                ((all_timestamps.hour == 15) & (all_timestamps.minute <= 30))
            ]
        
        return timestamps
    
    def _generate_ohlcv_data(self, ticker: str, timestamps: pd.DatetimeIndex) -> pd.DataFrame:
        """Generate realistic OHLCV data"""
        
        # Get or create base price for this ticker
        if ticker not in self.base_prices:
            # Assign realistic base prices based on ticker
            ticker_base_prices = {
                'RELIANCE': 2500,
                'TCS': 3500,
                'INFY': 1500,
                'HDFCBANK': 1600,
                'ICICIBANK': 1000,
                'SBIN': 600,
                'HINDUNILVR': 2400,
                'ITC': 400,
                'BHARTIARTL': 1200,
                'KOTAKBANK': 1800,
                'LT': 3200,
                'AXISBANK': 1100,
                'ASIANPAINT': 3000,
                'MARUTI': 12000,
                'TITAN': 3300,
                'BAJFINANCE': 7000,
                'WIPRO': 450,
                'HCLTECH': 1700,
                'NESTLEIND': 2400,
                'ULTRACEMCO': 9000,
            }
            self.base_prices[ticker] = ticker_base_prices.get(ticker, np.random.uniform(500, 3000))
        
        base_price = self.base_prices[ticker]
        num_periods = len(timestamps)
        
        # Generate returns with trend and volatility
        daily_return = 0.0005  # Slight upward trend
        daily_volatility = 0.02
        
        returns = np.random.normal(daily_return, daily_volatility, num_periods)
        
        # Apply random walk
        price_multipliers = (1 + returns).cumprod()
        close_prices = base_price * price_multipliers
        
        # Generate OHLC and Volume
        data = []
        for i, ts in enumerate(timestamps):
            close = close_prices[i]
            
            # Open price (close of previous period with small gap)
            if i == 0:
                open_price = base_price
            else:
                gap = np.random.normal(0, 0.002)  # Small gap
                open_price = close_prices[i-1] * (1 + gap)
            
            # High and Low (realistic spread)
            range_pct = np.random.uniform(0.01, 0.03)  # 1-3% range
            
            if close > open_price:
                # Bullish candle
                high = close * (1 + np.random.uniform(0.001, range_pct/2))
                low = open_price * (1 - np.random.uniform(0.001, range_pct/2))
            else:
                # Bearish candle
                high = open_price * (1 + np.random.uniform(0.001, range_pct/2))
                low = close * (1 - np.random.uniform(0.001, range_pct/2))
            
            # Volume (with some variation)
            base_volume = 1000000
            volume = int(base_volume * np.random.uniform(0.5, 2.0))
            
            data.append({
                'timestamp': ts,
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(close, 2),
                'volume': volume
            })
        
        df = pd.DataFrame(data)
        return df