"""
Base Strategy Class
All trading strategies must inherit from this
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional, List
import pandas as pd
from datetime import datetime, timedelta

from common.logging_utils import get_logger

logger = get_logger(__name__)


class BaseStrategy(ABC):
    """Abstract base class for all trading strategies"""
    
    def __init__(self, name: str, config: Optional[Dict] = None):
        """
        Initialize strategy
        
        Args:
            name: Strategy name (e.g., "ma_crossover")
            config: Strategy-specific configuration
        """
        self.name = name
        self.config = config or {}
        self.logger = get_logger(f"{__name__}.{name}")
    
    @abstractmethod
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """
        Analyze market data and generate signal
        
        Args:
            df: DataFrame with OHLCV data and timestamp
            ticker: Stock ticker symbol
            interval: Data interval (15min, 1hr, 1day)
        
        Returns:
            None if no signal, or Dict with:
            {
                'type': 'buy' | 'sell',
                'price': float,
                'target': float,
                'stopLoss': float,
                'confidence': int (0-100),
                'riskScore': int (0-100),
                'reasoning': str,
                'indicators': Dict
            }
        """
        pass
    
    @abstractmethod
    def get_required_periods(self) -> int:
        """
        Return minimum number of periods required for analysis
        For example, if strategy uses 50-period MA, return at least 50
        """
        pass
    
    def validate_signal(self, signal: Dict) -> bool:
        """
        Validate generated signal
        Override in subclass for custom validation
        """
        required_fields = ['type', 'price', 'target', 'stopLoss', 'confidence', 'reasoning']
        
        # Check required fields
        for field in required_fields:
            if field not in signal:
                self.logger.error(f"Missing required field: {field}")
                return False
        
        # Validate signal type
        if signal['type'] not in ['buy', 'sell']:
            self.logger.error(f"Invalid signal type: {signal['type']}")
            return False
        
        # Validate prices
        if signal['type'] == 'buy':
            # For buy signals: stopLoss < price < target
            if not (signal['stopLoss'] < signal['price'] < signal['target']):
                self.logger.error(
                    f"Invalid buy signal prices: SL={signal['stopLoss']}, "
                    f"Price={signal['price']}, Target={signal['target']}"
                )
                return False
        else:  # sell
            # For sell signals: target < price < stopLoss
            if not (signal['target'] < signal['price'] < signal['stopLoss']):
                self.logger.error(
                    f"Invalid sell signal prices: Target={signal['target']}, "
                    f"Price={signal['price']}, SL={signal['stopLoss']}"
                )
                return False
        
        # Validate confidence
        if not (0 <= signal['confidence'] <= 100):
            self.logger.error(f"Invalid confidence: {signal['confidence']}")
            return False
        
        return True
    
    def calculate_risk_score(self, signal: Dict) -> int:
        """
        Calculate risk score (0-100, higher = riskier)
        Override for custom risk calculation
        """
        # Calculate risk-reward ratio
        price = signal['price']
        target = signal['target']
        stop_loss = signal['stopLoss']
        
        if signal['type'] == 'buy':
            potential_profit = target - price
            potential_loss = price - stop_loss
        else:  # sell
            potential_profit = price - target
            potential_loss = stop_loss - price
        
        if potential_loss <= 0:
            return 100  # Invalid, maximum risk
        
        risk_reward_ratio = potential_profit / potential_loss
        
        # Convert to risk score (inverse relationship)
        # RR >= 3: Low risk (20)
        # RR = 2: Medium risk (40)
        # RR = 1: High risk (70)
        # RR < 1: Very high risk (90+)
        
        if risk_reward_ratio >= 3:
            risk_score = 20
        elif risk_reward_ratio >= 2:
            risk_score = 40
        elif risk_reward_ratio >= 1.5:
            risk_score = 60
        elif risk_reward_ratio >= 1:
            risk_score = 70
        else:
            risk_score = min(90 + int((1 - risk_reward_ratio) * 20), 100)
        
        return risk_score
    
    def prepare_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare dataframe for analysis
        Ensure proper types and sort order
        """
        df = df.copy()
        
        # Ensure datetime
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Sort by timestamp
        df = df.sort_values('timestamp')
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df