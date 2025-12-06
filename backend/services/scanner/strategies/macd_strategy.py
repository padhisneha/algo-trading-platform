"""
MACD (Moving Average Convergence Divergence) Strategy
"""
from typing import Dict, Optional
import pandas as pd

from services.scanner.strategies.base_strategy import BaseStrategy
from utils.indicators import macd, sma


class MACDStrategy(BaseStrategy):
    """
    MACD Strategy
    
    Buy: MACD line crosses above signal line
    Sell: MACD line crosses below signal line
    """
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'fast_period': 12,
            'slow_period': 26,
            'signal_period': 9,
            'histogram_threshold': 0.1,  # Minimum histogram value
            'use_trend_filter': True,     # Only trade in direction of trend
            'trend_ma_period': 200,
        }
        
        merged_config = {**default_config, **(config or {})}
        super().__init__("macd_strategy", merged_config)
    
    def get_required_periods(self) -> int:
        return max(
            self.config['slow_period'] + self.config['signal_period'],
            self.config['trend_ma_period'] if self.config['use_trend_filter'] else 0
        ) + 5
    
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """Analyze for MACD signals"""
        
        df = self.prepare_dataframe(df)
        
        if len(df) < self.get_required_periods():
            return None
        
        # Calculate MACD
        macd_line, signal_line, histogram = macd(
            df['close'],
            self.config['fast_period'],
            self.config['slow_period'],
            self.config['signal_period']
        )
        
        df['macd'] = macd_line
        df['macd_signal'] = signal_line
        df['macd_histogram'] = histogram
        
        # Trend filter
        if self.config['use_trend_filter']:
            df['trend_ma'] = sma(df['close'], self.config['trend_ma_period'])
        
        latest = df.iloc[-1]
        previous = df.iloc[-2]
        
        if pd.isna(latest['macd']) or pd.isna(latest['macd_signal']):
            return None
        
        signal = None
        
        # Buy Signal: MACD crosses above signal line
        if (previous['macd'] <= previous['macd_signal'] and 
            latest['macd'] > latest['macd_signal'] and
            abs(latest['macd_histogram']) > self.config['histogram_threshold']):
            
            # Trend filter
            if self.config['use_trend_filter']:
                if pd.isna(latest['trend_ma']) or latest['close'] < latest['trend_ma']:
                    return None
            
            signal = self._generate_buy_signal(df, latest)
        
        # Sell Signal: MACD crosses below signal line
        elif (previous['macd'] >= previous['macd_signal'] and 
              latest['macd'] < latest['macd_signal']):
            
            signal = self._generate_sell_signal(df, latest)
        
        if signal and not self.validate_signal(signal):
            return None
        
        if signal:
            signal['riskScore'] = self.calculate_risk_score(signal)
        
        return signal
    
    def _generate_buy_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate buy signal"""
        
        price = latest['close']
        
        # Stop loss below recent swing low
        lookback = min(20, len(df))
        recent_low = df['low'].tail(lookback).min()
        stop_loss = recent_low * 0.98
        
        # Target based on risk-reward
        risk = price - stop_loss
        target = price + (risk * 2.5)
        
        # Confidence based on histogram strength
        histogram_strength = abs(latest['macd_histogram'])
        confidence = 65
        
        if histogram_strength > 0.5:
            confidence += 15
        elif histogram_strength > 0.2:
            confidence += 10
        
        # Check for divergence
        if self._check_bullish_divergence(df):
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'buy',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"MACD line crossed above signal line. "
                f"Histogram: {latest['macd_histogram']:.2f}. "
                f"Price above {self.config['trend_ma_period']}-MA." 
                if self.config['use_trend_filter'] else ""
            ),
            'indicators': {
                'macd': round(latest['macd'], 2),
                'macd_signal': round(latest['macd_signal'], 2),
                'macd_histogram': round(latest['macd_histogram'], 2),
            }
        }
    
    def _generate_sell_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate sell signal"""
        
        price = latest['close']
        
        lookback = min(20, len(df))
        recent_high = df['high'].tail(lookback).max()
        stop_loss = recent_high * 1.02
        
        risk = stop_loss - price
        target = price - (risk * 2)
        
        confidence = 75
        
        return {
            'type': 'sell',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': f"MACD line crossed below signal line. Exit signal.",
            'indicators': {
                'macd': round(latest['macd'], 2),
                'macd_signal': round(latest['macd_signal'], 2),
                'macd_histogram': round(latest['macd_histogram'], 2),
            }
        }
    
    def _check_bullish_divergence(self, df: pd.DataFrame, lookback: int = 14) -> bool:
        """Check for bullish MACD divergence"""
        if len(df) < lookback:
            return False
        
        recent_df = df.tail(lookback)
        
        price_lows = recent_df['low'].nsmallest(2)
        if len(price_lows) < 2:
            return False
        
        if price_lows.iloc[0] >= price_lows.iloc[1]:
            return False
        
        macd_at_lows = recent_df.loc[price_lows.index, 'macd']
        
        if len(macd_at_lows) >= 2 and macd_at_lows.iloc[0] < macd_at_lows.iloc[1]:
            return True
        
        return False