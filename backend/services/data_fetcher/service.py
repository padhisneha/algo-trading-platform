"""
Data Fetcher Service - Main orchestrator
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional
import yaml
from pathlib import Path

from services.data_fetcher.datasources.yahoo import YahooFinanceDataSource
from services.data_fetcher.file_manager import DataFileManager
from common.firebase_client import get_firestore
from common.logging_utils import get_logger
from models.market_data import DataFetchStatus

logger = get_logger(__name__)


class DataFetcherService:
    """Main service for fetching and managing market data"""
    
    def __init__(self, use_mock: bool = True):
        """
        Initialize Data Fetcher Service
        
        Args:
            use_mock: If True, use mock data source. If False, use real data source.
        """
        self.file_manager = DataFileManager()
        self.db = get_firestore()
        
        # Load configuration
        self.config = self._load_config()
        
        # Initialize data sources
        from services.data_fetcher.datasources.mock import MockDataSource
        
        self.data_sources = {
            'yahoo_finance': YahooFinanceDataSource(),
            'mock': MockDataSource()
        }
        
        # Select primary source based on parameter
        if use_mock:
            self.primary_source = self.data_sources['mock']
            logger.info("🎭 Using MOCK data source for development")
        else:
            self.primary_source = self.data_sources.get(
                self.config['data_sources']['primary']
            )
            logger.info(f"📊 Using {self.config['data_sources']['primary']} data source")
    
    def _load_config(self) -> dict:
        """Load configuration from YAML file"""
        config_path = Path(__file__).parent / 'config.yml'
        
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info("✅ Configuration loaded")
            return config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            raise
    
    async def fetch_ticker_data(
        self,
        ticker: str,
        interval: str,
        duration_days: Optional[int] = None
    ) -> bool:
        """
        Fetch data for a single ticker and interval
        Returns True if successful
        """
        try:
            # Update status to in_progress
            self._update_firebase_status(ticker, interval, "in_progress")
            
            # Calculate date range
            if duration_days is None:
                duration_days = self.config['intervals'][interval]['duration_days']
            
            end_date = datetime.now()
            start_date = end_date - timedelta(days=duration_days)
            
            logger.info(f"📥 Fetching {ticker} {interval} for {duration_days} days")
            
            # Fetch data
            market_data = await self.primary_source.fetch_historical(
                ticker=ticker,
                interval=interval,
                start_date=start_date,
                end_date=end_date
            )
            
            if market_data.recordCount == 0:
                logger.warning(f"⚠️ No data fetched for {ticker} {interval}")
                self._update_firebase_status(
                    ticker, interval, "failed",
                    error="No data returned from source"
                )
                return False
            
            # Save to file
            success = self.file_manager.write_data(market_data)
            
            if not success:
                self._update_firebase_status(
                    ticker, interval, "failed",
                    error="Failed to write to file"
                )
                return False
            
            # Update status to success
            self._update_firebase_status(
                ticker, interval, "success",
                record_count=market_data.recordCount,
                start_date=market_data.data[0].timestamp if market_data.data else None,
                end_date=market_data.data[-1].timestamp if market_data.data else None
            )
            
            logger.info(f"✅ Successfully fetched {ticker} {interval}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error fetching {ticker} {interval}: {e}")
            self._update_firebase_status(
                ticker, interval, "failed",
                error=str(e)
            )
            return False
    
    async def fetch_all_tickers(
        self,
        interval: Optional[str] = None,
        duration_days: Optional[int] = None
    ):
        """
        Fetch data for all configured tickers
        If interval is None, fetch all enabled intervals
        """
        tickers = self.config['tickers']
        
        # Determine which intervals to fetch
        if interval:
            intervals = [interval]
        else:
            intervals = [
                i for i, config in self.config['intervals'].items()
                if config.get('enabled', True)
            ]
        
        logger.info(f"📊 Fetching data for {len(tickers)} tickers, {len(intervals)} intervals")
        
        # Fetch data for each ticker and interval
        tasks = []
        for ticker in tickers:
            for intv in intervals:
                task = self.fetch_ticker_data(ticker, intv, duration_days)
                tasks.append(task)
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successes and failures
        successes = sum(1 for r in results if r is True)
        failures = len(results) - successes
        
        logger.info(f"✅ Fetch complete: {successes} succeeded, {failures} failed")
    
    def _update_firebase_status(
        self,
        ticker: str,
        interval: str,
        status: str,
        record_count: int = 0,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        error: Optional[str] = None
    ):
        """Update data fetch status in Firebase"""
        try:
            doc_ref = self.db.collection('market_data_status').document(ticker)
            
            # Get existing document
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
            else:
                data = {
                    'ticker': ticker,
                    'intervals': {}
                }
            
            # Update interval status
            data['intervals'][interval] = {
                'lastFetched': datetime.now(),
                'status': status,
                'recordCount': record_count,
                'startDate': start_date,
                'endDate': end_date,
                'error': error
            }
            data['lastUpdated'] = datetime.now()
            
            # Save to Firebase
            doc_ref.set(data)
            
            logger.debug(f"Updated Firebase status for {ticker} {interval}: {status}")
            
        except Exception as e:
            logger.error(f"Error updating Firebase status: {e}")
    
    def get_ticker_status(self, ticker: str) -> Optional[dict]:
        """Get fetch status for a ticker from Firebase"""
        try:
            doc = self.db.collection('market_data_status').document(ticker).get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            logger.error(f"Error getting ticker status: {e}")
            return None