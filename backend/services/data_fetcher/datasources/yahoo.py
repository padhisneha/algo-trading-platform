"""
Yahoo Finance data source implementation with rate limiting
"""
import yfinance as yf
from datetime import datetime
import pandas as pd
import time
from typing import Optional

from services.data_fetcher.datasources.base import BaseDataSource
from models.market_data import MarketDataResponse
from utils.rate_limiter import RateLimiter


# Global rate limiter: 2 requests per 5 seconds (conservative)
yahoo_rate_limiter = RateLimiter(max_calls=2, time_window=5)


class YahooFinanceDataSource(BaseDataSource):
    """Yahoo Finance data source with rate limiting"""
    
    def __init__(self):
        super().__init__("yahoo_finance")
        
        # Ticker suffix mappings for Indian stocks
        self.exchange_suffixes = {
            'NSE': '.NS',
            'BSE': '.BO'
        }
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 2  # seconds
    
    async def fetch_historical(
        self,
        ticker: str,
        interval: str,
        start_date: datetime,
        end_date: datetime
    ) -> MarketDataResponse:
        """Fetch historical data from Yahoo Finance with rate limiting"""
        
        self.logger.info(f"Fetching {ticker} {interval} from {start_date.date()} to {end_date.date()}")
        
        # Try both exchanges for Indian stocks
        exchanges = ['NSE', 'BSE'] if not ticker.startswith(('AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN')) else [None]
        
        for exchange in exchanges:
            for attempt in range(self.max_retries):
                try:
                    yahoo_ticker = self._format_ticker(ticker, exchange) if exchange else ticker
                    
                    self.logger.debug(f"Attempt {attempt + 1}/{self.max_retries}: {yahoo_ticker}")
                    
                    # Apply rate limiting
                    yahoo_rate_limiter.wait_if_needed()
                    
                    # Convert interval
                    yahoo_interval = self._standardize_interval(interval)
                    
                    # Fetch data using download (simpler, more reliable)
                    df = yf.download(
                        yahoo_ticker,
                        start=start_date,
                        end=end_date,
                        interval=yahoo_interval,
                        progress=False,
                        show_errors=False,
                        timeout=10
                    )
                    
                    if df.empty:
                        self.logger.debug(f"No data from {yahoo_ticker}")
                        break  # Try next exchange
                    
                    # Standardize DataFrame
                    df = self._standardize_dataframe(df)
                    
                    # Validate
                    if not self._validate_dataframe(df):
                        self.logger.warning(f"Invalid data from {yahoo_ticker}")
                        break
                    
                    # Create response
                    response = self._create_response(ticker, interval, df)
                    
                    self.logger.info(f"✅ Fetched {response.recordCount} records for {ticker}")
                    return response
                    
                except Exception as e:
                    self.logger.debug(f"Attempt {attempt + 1} failed for {yahoo_ticker}: {e}")
                    
                    # If rate limited, wait longer
                    if "429" in str(e) or "Too Many Requests" in str(e):
                        wait_time = self.retry_delay * (attempt + 1) * 2
                        self.logger.warning(f"Rate limited! Waiting {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        time.sleep(self.retry_delay * (attempt + 1))
                    
                    if attempt == self.max_retries - 1:
                        break  # Try next exchange
        
        # All attempts failed
        self.logger.warning(f"⚠️ Could not fetch data for {ticker}")
        return MarketDataResponse(
            ticker=ticker,
            interval=interval,
            data=[],
            source=self.name,
            fetchedAt=datetime.now(),
            recordCount=0
        )
    
    def _format_ticker(self, ticker: str, exchange: Optional[str] = 'NSE') -> str:
        """Format ticker for Yahoo Finance"""
        if '.' in ticker:
            return ticker
        
        if exchange:
            suffix = self.exchange_suffixes.get(exchange, '.NS')
            return f"{ticker}{suffix}"
        
        return ticker
    
    def _standardize_interval(self, interval: str) -> str:
        """Convert interval format"""
        interval_map = {
            "15min": "15m",
            "1hr": "1h",
            "1day": "1d"
        }
        return interval_map.get(interval, interval)
    
    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert Yahoo Finance DataFrame to standard format"""
        
        df = df.reset_index()
        
        # Handle multi-level columns
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
        
        # Rename columns
        column_mapping = {
            'Date': 'timestamp',
            'Datetime': 'timestamp',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume',
            'Adj Close': 'adj_close'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Ensure timestamp column exists
        if 'timestamp' not in df.columns:
            if df.index.name in ['Date', 'Datetime']:
                df['timestamp'] = df.index
            else:
                raise ValueError("No timestamp column found")
        
        # Convert to datetime
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Select required columns
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        df = df[required_cols]
        
        # Clean data
        df = df.sort_values('timestamp')
        df = df.dropna()
        df = df.reset_index(drop=True)
        
        return df