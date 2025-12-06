"""
Breakout Strategy
Generates buy signal when price breaks above resistance with volume
Generates sell signal when price breaks below support
"""
from typing import Dict, Optional
import pandas as pd
import numpy as np

from services.scanner.strategies.base_strategy import BaseStrategy
from utils.indicators import sma, atr


class BreakoutStrategy(BaseStrategy):
    """
    Price Breakout Strategy
    
    Buy: Price breaks above recent high with volume confirmation
    Sell: Price breaks below recent low
    """
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'lookback_period': 20,     # Period to find highs/lows
            'volume_threshold': 1.5,    # Volume must be 1.5x average
            'min_consolidation': 5,     # Min periods of consolidation before breakout
            'atr_period': 14,
            'atr_multiplier': 2,        # Stop loss = price - (ATR * multiplier)
        }
        
        merged_config = {**default_config, **(config or {})}
        super().__init__("breakout", merged_config)
    
    def get_required_periods(self) -> int:
        """Need lookback period + some buffer"""
        return self.config['lookback_period'] + 20
    
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """Analyze for breakout signals"""
        
        df = self.prepare_dataframe(df)
        
        if len(df) < self.get_required_periods():
            self.logger.debug(f"Insufficient data for {ticker}")
            return None
        
        # Calculate indicators
        df['volume_avg'] = df['volume'].rolling(window=20).mean()
        df['atr'] = atr(df['high'], df['low'], df['close'], self.config['atr_period'])
        
        # Find resistance and support levels
        lookback = self.config['lookback_period']
        df['resistance'] = df['high'].rolling(window=lookback).max()
        df['support'] = df['low'].rolling(window=lookback).min()
        
        # Get latest values
        latest = df.iloc[-1]
        previous = df.iloc[-2]
        
        signal = None
        
        # Buy Signal: Bullish breakout
        if (latest['close'] > previous['resistance'] and 
            previous['close'] <= previous['resistance']):
            
            # Volume confirmation
            volume_ratio = latest['volume'] / latest['volume_avg'] if latest['volume_avg'] > 0 else 0
            
            if volume_ratio >= self.config['volume_threshold']:
                # Check for consolidation before breakout
                if self._check_consolidation(df, lookback):
                    signal = self._generate_buy_signal(df, latest, volume_ratio)
                else:
                    self.logger.debug(f"{ticker}: Breakout without consolidation - skipping")
            else:
                self.logger.debug(f"{ticker}: Breakout without volume - skipping")
        
        # Sell Signal: Bearish breakdown
        elif (latest['close'] < previous['support'] and 
              previous['close'] >= previous['support']):
            
            signal = self._generate_sell_signal(df, latest)
        
        if signal and not self.validate_signal(signal):
            return None
        
        if signal:
            signal['riskScore'] = self.calculate_risk_score(signal)
        
        return signal
    
    def _check_consolidation(self, df: pd.DataFrame, lookback: int) -> bool:
        """
        Check if price was consolidating before breakout
        Consolidation = price range < 5% for min_consolidation periods
        """
        min_periods = self.config['min_consolidation']
        
        if len(df) < lookback + min_periods:
            return False
        
        # Get price range before breakout
        consolidation_df = df.iloc[-(lookback + min_periods):-2]
        
        high = consolidation_df['high'].max()
        low = consolidation_df['low'].min()
        
        range_pct = ((high - low) / low) * 100
        
        # Consider it consolidation if range < 5%
        return range_pct < 5
    
    def _generate_buy_signal(
        self, 
        df: pd.DataFrame, 
        latest: pd.Series,
        volume_ratio: float
    ) -> Dict:
        """Generate buy signal for breakout"""
        
        price = latest['close']
        resistance = latest['resistance']
        
        # Stop loss: Below previous resistance (now support) minus ATR buffer
        stop_loss = resistance - (latest['atr'] * self.config['atr_multiplier'])
        
        # Target: Based on average move after breakout
        risk = price - stop_loss
        target = price + (risk * 3)  # 3:1 RR for breakouts
        
        # Calculate confidence
        confidence = 70  # Base confidence for breakouts
        
        # Higher confidence for strong volume
        if volume_ratio > 2:
            confidence += 10
        elif volume_ratio > 1.5:
            confidence += 5
        
        # Check how far price broke above resistance
        breakout_strength = ((price - resistance) / resistance) * 100
        if breakout_strength > 2:
            confidence += 10
        elif breakout_strength > 1:
            confidence += 5
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'buy',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Price broke above {lookback}-period resistance (₹{resistance:.2f}) "
                f"with {volume_ratio:.2f}x volume. "
                f"Breakout strength: {breakout_strength:.2f}%"
            ),
            'indicators': {
                'resistance': round(resistance, 2),
                'breakout_strength_pct': round(breakout_strength, 2),
                'volume_ratio': round(volume_ratio, 2),
                'atr': round(latest['atr'], 2),
            }
        }
    
    def _generate_sell_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate sell signal for breakdown"""
        
        price = latest['close']
        support = latest['support']
        
        # Stop loss: Above previous support (now resistance) plus ATR buffer
        stop_loss = support + (latest['atr'] * self.config['atr_multiplier'])
        
        # Target: Based on breakdown move
        risk = stop_loss - price
        target = price - (risk * 2)
        
        confidence = 75  # Breakdowns are generally reliable
        
        breakdown_strength = ((support - price) / support) * 100
        if breakdown_strength > 2:
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'sell',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Price broke below {self.config['lookback_period']}-period "
                f"support (₹{support:.2f}). Breakdown signal."
            ),
            'indicators': {
                'support': round(support, 2),
                'breakdown_strength_pct': round(breakdown_strength, 2),
                'atr': round(latest['atr'], 2),
            }
        }