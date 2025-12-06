"""
Scanner Engine - Orchestrates strategy execution and signal generation
"""
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import pandas as pd
import uuid

from services.scanner.strategy_loader import StrategyLoader
from services.data_fetcher.file_manager import DataFileManager
from common.firebase_client import get_firestore
from common.logging_utils import get_logger
from models.signals import SignalCreate, Signal

logger = get_logger(__name__)


class ScannerEngine:
    """Main scanner engine that runs strategies and generates signals"""
    
    def __init__(self):
        self.strategy_loader = StrategyLoader()
        self.file_manager = DataFileManager()
        self.db = get_firestore()
    
    def scan_ticker(
        self,
        ticker: str,
        interval: str,
        strategy_name: str,
        user_id: Optional[str] = None
    ) -> Optional[Signal]:
        """
        Run a strategy on a ticker and generate signal
        
        Args:
            ticker: Stock ticker symbol
            interval: Data interval (15min, 1hr, 1day)
            strategy_name: Name of strategy to run
            user_id: Optional user ID for user-specific signals
        
        Returns:
            Signal object if generated, None otherwise
        """
        try:
            # Get strategy
            strategy = self.strategy_loader.get_strategy(strategy_name)
            if not strategy:
                logger.error(f"Strategy not found: {strategy_name}")
                return None
            
            # Load market data
            data = self.file_manager.read_data(ticker, interval)
            if not data or not data.get('data'):
                logger.warning(f"No data found for {ticker} {interval}")
                return None
            
            # Convert to DataFrame
            df = pd.DataFrame(data['data'])
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Run strategy
            logger.debug(f"Running {strategy_name} on {ticker} {interval}")
            signal_data = strategy.analyze(df, ticker, interval)
            
            if not signal_data:
                logger.debug(f"No signal generated for {ticker}")
                return None
            
            # Create signal object
            signal = self._create_signal(
                ticker=ticker,
                interval=interval,
                strategy_name=strategy_name,
                signal_data=signal_data,
                user_id=user_id
            )
            
            # Save to Firebase
            self._save_signal(signal)
            
            logger.info(
                f"✅ Generated {signal.type.upper()} signal for {ticker} "
                f"(confidence: {signal.confidence}%)"
            )
            
            return signal
            
        except Exception as e:
            logger.error(f"Error scanning {ticker} with {strategy_name}: {e}")
            return None
    
    def scan_all_tickers(
        self,
        interval: str = "1day",
        strategies: Optional[List[str]] = None
    ) -> List[Signal]:
        """
        Scan all available tickers with specified strategies
        
        Args:
            interval: Data interval to scan
            strategies: List of strategy names (None = all strategies)
        
        Returns:
            List of generated signals
        """
        signals = []
        
        # Get all available tickers from data files
        tickers = self._get_available_tickers(interval)
        
        if not tickers:
            logger.warning(f"No tickers found with {interval} data")
            return signals
        
        # Get strategies to run
        if strategies is None:
            strategies = self.strategy_loader.list_strategies()
        
        logger.info(
            f"🔍 Scanning {len(tickers)} tickers with {len(strategies)} strategies"
        )
        
        # Scan each ticker with each strategy
        for ticker in tickers:
            for strategy_name in strategies:
                signal = self.scan_ticker(ticker, interval, strategy_name)
                if signal:
                    signals.append(signal)
        
        logger.info(f"✅ Scan complete: Generated {len(signals)} signals")
        return signals
    
    def _create_signal(
        self,
        ticker: str,
        interval: str,
        strategy_name: str,
        signal_data: Dict,
        user_id: Optional[str] = None
    ) -> Signal:
        """Create a Signal object from strategy output"""
        
        signal_id = str(uuid.uuid4())
        now = datetime.now()
        
        # Signals expire after 24 hours
        expires_at = now + timedelta(hours=24)
        
        signal = Signal(
            signalId=signal_id,
            userId=user_id,
            ticker=ticker,
            type=signal_data['type'],
            source="strategy",
            strategyId=strategy_name,
            timeframe=interval,
            price=signal_data['price'],
            stopLoss=signal_data['stopLoss'],
            target=signal_data['target'],
            confidence=signal_data['confidence'],
            riskScore=signal_data.get('riskScore', 50),
            indicators=signal_data.get('indicators', {}),
            reasoning=signal_data['reasoning'],
            generatedAt=now,
            expiresAt=expires_at,
            status="pending"
        )
        
        return signal
    
    def _save_signal(self, signal: Signal):
        """Save signal to Firebase"""
        try:
            doc_ref = self.db.collection('signals').document(signal.signalId)
            
            # Convert to dict
            signal_dict = signal.dict()
            
            # Save to Firestore
            doc_ref.set(signal_dict)
            
            logger.debug(f"Saved signal {signal.signalId} to Firebase")
            
        except Exception as e:
            logger.error(f"Error saving signal to Firebase: {e}")
    
    def _get_available_tickers(self, interval: str) -> List[str]:
        """Get list of tickers that have data for the specified interval"""
        tickers = []
        
        files = self.file_manager.list_all_files()
        
        for file_info in files:
            if file_info['interval'] == interval:
                tickers.append(file_info['ticker'])
        
        return sorted(list(set(tickers)))
    
    def get_active_signals(
        self,
        ticker: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> List[Dict]:
        """Get active (non-expired, pending) signals from Firebase"""
        try:
            query = self.db.collection('signals')
            
            # Filter by status
            query = query.where('status', '==', 'pending')
            
            # Filter by expiry
            query = query.where('expiresAt', '>', datetime.now())
            
            # Filter by ticker if specified
            if ticker:
                query = query.where('ticker', '==', ticker)
            
            # Filter by user if specified
            if user_id:
                query = query.where('userId', '==', user_id)
            
            # Execute query
            docs = query.stream()
            
            signals = [doc.to_dict() for doc in docs]
            
            return signals
            
        except Exception as e:
            logger.error(f"Error getting active signals: {e}")
            return []