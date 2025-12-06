"""
Moving Average Crossover Strategy
Generates buy signal when fast MA crosses above slow MA
Generates sell signal when fast MA crosses below slow MA
"""
from typing import Dict, Optional
import pandas as pd

from services.scanner.strategies.base_strategy import BaseStrategy
from utils.indicators import sma, ema


class MovingAverageCrossover(BaseStrategy):
    """
    Simple Moving Average Crossover Strategy
    
    Buy: Fast MA crosses above Slow MA with volume confirmation
    Sell: Fast MA crosses below Slow MA
    """
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'fast_period': 20,
            'slow_period': 50,
            'use_ema': False,  # Use SMA by default, set True for EMA
            'volume_threshold': 1.2,  # Volume must be 1.2x average
            'min_confidence': 60,
        }
        
        # Merge with provided config
        merged_config = {**default_config, **(config or {})}
        super().__init__("ma_crossover", merged_config)
    
    def get_required_periods(self) -> int:
        """Need at least slow_period + 1 for crossover detection"""
        return self.config['slow_period'] + 1
    
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """Analyze for MA crossover signals"""
        
        # Prepare dataframe
        df = self.prepare_dataframe(df)
        
        # Check if we have enough data
        if len(df) < self.get_required_periods():
            self.logger.debug(
                f"Insufficient data for {ticker}: {len(df)} < {self.get_required_periods()}"
            )
            return None
        
        # Calculate moving averages
        ma_func = ema if self.config['use_ema'] else sma
        
        df['ma_fast'] = ma_func(df['close'], self.config['fast_period'])
        df['ma_slow'] = ma_func(df['close'], self.config['slow_period'])
        
        # Calculate volume average
        df['volume_avg'] = df['volume'].rolling(window=20).mean()
        
        # Get latest and previous values
        latest = df.iloc[-1]
        previous = df.iloc[-2]
        
        # Check if we have valid MA values
        if pd.isna(latest['ma_fast']) or pd.isna(latest['ma_slow']):
            return None
        
        signal = None
        
        # Buy Signal: Fast crosses above Slow
        if (previous['ma_fast'] <= previous['ma_slow'] and 
            latest['ma_fast'] > latest['ma_slow']):
            
            # Volume confirmation
            volume_ratio = latest['volume'] / latest['volume_avg'] if latest['volume_avg'] > 0 else 0
            
            if volume_ratio >= self.config['volume_threshold']:
                signal = self._generate_buy_signal(df, latest, volume_ratio)
            else:
                self.logger.debug(
                    f"{ticker}: MA crossover detected but insufficient volume "
                    f"(ratio: {volume_ratio:.2f})"
                )
        
        # Sell Signal: Fast crosses below Slow
        elif (previous['ma_fast'] >= previous['ma_slow'] and 
              latest['ma_fast'] < latest['ma_slow']):
            
            signal = self._generate_sell_signal(df, latest)
        
        # Validate signal
        if signal and not self.validate_signal(signal):
            self.logger.error(f"Generated invalid signal for {ticker}")
            return None
        
        # Add risk score
        if signal:
            signal['riskScore'] = self.calculate_risk_score(signal)
        
        return signal
    
    def _generate_buy_signal(
        self, 
        df: pd.DataFrame, 
        latest: pd.Series,
        volume_ratio: float
    ) -> Dict:
        """Generate buy signal"""
        
        price = latest['close']
        
        # Calculate stop loss: Below recent low or slow MA
        lookback = min(10, len(df))
        recent_low = df['low'].tail(lookback).min()
        stop_loss = min(recent_low, latest['ma_slow']) * 0.99  # 1% buffer
        
        # Calculate target: 2:1 risk-reward ratio
        risk = price - stop_loss
        target = price + (risk * 2)
        
        # Calculate confidence based on:
        # 1. Distance between MAs (wider = more confident)
        # 2. Volume ratio
        # 3. Price relative to MAs
        
        ma_distance_pct = ((latest['ma_fast'] - latest['ma_slow']) / latest['ma_slow']) * 100
        
        confidence = 60  # Base confidence
        
        # Bonus for strong MA separation
        if ma_distance_pct > 2:
            confidence += 10
        elif ma_distance_pct > 1:
            confidence += 5
        
        # Bonus for high volume
        if volume_ratio > 1.5:
            confidence += 10
        elif volume_ratio > 1.2:
            confidence += 5
        
        # Bonus if price is above both MAs
        if price > latest['ma_fast'] and price > latest['ma_slow']:
            confidence += 10
        
        confidence = min(confidence, 95)  # Cap at 95
        
        return {
            'type': 'buy',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Fast MA ({self.config['fast_period']}) crossed above "
                f"Slow MA ({self.config['slow_period']}) with {volume_ratio:.2f}x volume. "
                f"MA separation: {ma_distance_pct:.2f}%"
            ),
            'indicators': {
                'ma_fast': round(latest['ma_fast'], 2),
                'ma_slow': round(latest['ma_slow'], 2),
                'volume_ratio': round(volume_ratio, 2),
                'ma_distance_pct': round(ma_distance_pct, 2),
            }
        }
    
    def _generate_sell_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate sell signal (exit signal)"""
        
        price = latest['close']
        
        # For sell signals (exits), we reverse the logic
        # Stop loss: Above recent high
        lookback = min(10, len(df))
        recent_high = df['high'].tail(lookback).max()
        stop_loss = max(recent_high, latest['ma_slow']) * 1.01  # 1% buffer
        
        # Target: Conservative exit
        risk = stop_loss - price
        target = price - (risk * 1.5)
        
        ma_distance_pct = abs((latest['ma_fast'] - latest['ma_slow']) / latest['ma_slow']) * 100
        
        confidence = 70  # Sell signals are generally more confident
        
        if ma_distance_pct > 2:
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'sell',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"Fast MA ({self.config['fast_period']}) crossed below "
                f"Slow MA ({self.config['slow_period']}). Exit signal."
            ),
            'indicators': {
                'ma_fast': round(latest['ma_fast'], 2),
                'ma_slow': round(latest['ma_slow'], 2),
                'ma_distance_pct': round(ma_distance_pct, 2),
            }
        }