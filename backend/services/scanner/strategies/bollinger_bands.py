"""
Bollinger Bands Strategy
"""
from typing import Dict, Optional
import pandas as pd

from services.scanner.strategies.base_strategy import BaseStrategy
from utils.indicators import bollinger_bands, rsi


class BollingerBandsStrategy(BaseStrategy):
    """
    Bollinger Bands Mean Reversion Strategy
    
    Buy: Price touches lower band + oversold RSI
    Sell: Price touches upper band + overbought RSI
    """
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'bb_period': 20,
            'bb_std_dev': 2,
            'rsi_period': 14,
            'rsi_oversold': 30,
            'rsi_overbought': 70,
            'squeeze_threshold': 0.02,  # Identify squeeze (low volatility)
        }
        
        merged_config = {**default_config, **(config or {})}
        super().__init__("bollinger_bands", merged_config)
    
    def get_required_periods(self) -> int:
        return max(self.config['bb_period'], self.config['rsi_period']) + 5
    
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """Analyze for Bollinger Bands signals"""
        
        df = self.prepare_dataframe(df)
        
        if len(df) < self.get_required_periods():
            return None
        
        # Calculate Bollinger Bands
        upper, middle, lower = bollinger_bands(
            df['close'],
            self.config['bb_period'],
            self.config['bb_std_dev']
        )
        
        df['bb_upper'] = upper
        df['bb_middle'] = middle
        df['bb_lower'] = lower
        df['bb_width'] = (upper - lower) / middle
        
        # Calculate RSI
        df['rsi'] = rsi(df['close'], self.config['rsi_period'])
        
        latest = df.iloc[-1]
        previous = df.iloc[-2]
        
        if pd.isna(latest['bb_upper']) or pd.isna(latest['rsi']):
            return None
        
        signal = None
        
        # Buy Signal: Price at lower band + oversold RSI
        if (latest['close'] <= latest['bb_lower'] and 
            latest['rsi'] < self.config['rsi_oversold']):
            
            signal = self._generate_buy_signal(df, latest)
        
        # Sell Signal: Price at upper band + overbought RSI
        elif (latest['close'] >= latest['bb_upper'] and 
              latest['rsi'] > self.config['rsi_overbought']):
            
            signal = self._generate_sell_signal(df, latest)
        
        if signal and not self.validate_signal(signal):
            return None
        
        if signal:
            signal['riskScore'] = self.calculate_risk_score(signal)
        
        return signal
    
    def _generate_buy_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate buy signal"""
        
        price = latest['close']
        
        # Stop loss below lower band
        stop_loss = latest['bb_lower'] * 0.98
        
        # Target at middle band (mean reversion)
        target = latest['bb_middle']
        
        # Confidence based on RSI and band width
        confidence = 70
        
        if latest['rsi'] < 25:  # Deeply oversold
            confidence += 10
        
        # Check for squeeze (low volatility - potential breakout)
        if latest['bb_width'] < self.config['squeeze_threshold']:
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'buy',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Price touched lower Bollinger Band (₹{latest['bb_lower']:.2f}) "
                f"with oversold RSI ({latest['rsi']:.2f}). Mean reversion expected."
            ),
            'indicators': {
                'bb_upper': round(latest['bb_upper'], 2),
                'bb_middle': round(latest['bb_middle'], 2),
                'bb_lower': round(latest['bb_lower'], 2),
                'bb_width': round(latest['bb_width'], 4),
                'rsi': round(latest['rsi'], 2),
            }
        }
    
    def _generate_sell_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate sell signal"""
        
        price = latest['close']
        
        # Stop loss above upper band
        stop_loss = latest['bb_upper'] * 1.02
        
        # Target at middle band
        target = latest['bb_middle']
        
        confidence = 75
        
        if latest['rsi'] > 75:
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'sell',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Price touched upper Bollinger Band (₹{latest['bb_upper']:.2f}) "
                f"with overbought RSI ({latest['rsi']:.2f})."
            ),
            'indicators': {
                'bb_upper': round(latest['bb_upper'], 2),
                'bb_middle': round(latest['bb_middle'], 2),
                'bb_lower': round(latest['bb_lower'], 2),
                'rsi': round(latest['rsi'], 2),
            }
        }