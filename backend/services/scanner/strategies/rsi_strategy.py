"""
RSI (Relative Strength Index) Strategy
Generates buy signal when RSI is oversold (< 30)
Generates sell signal when RSI is overbought (> 70)
"""
from typing import Dict, Optional
import pandas as pd

from services.scanner.strategies.base_strategy import BaseStrategy
from utils.indicators import rsi, sma


class RSIStrategy(BaseStrategy):
    """
    RSI Oversold/Overbought Strategy
    
    Buy: RSI crosses above oversold threshold (default 30) with confirmation
    Sell: RSI crosses below overbought threshold (default 70)
    """
    
    def __init__(self, config: Optional[Dict] = None):
        default_config = {
            'rsi_period': 14,
            'oversold_threshold': 30,
            'overbought_threshold': 70,
            'confirmation_period': 3,  # Wait for 3 periods of confirmation
            'use_sma_filter': True,    # Only buy if price above 50 SMA
            'sma_period': 50,
        }
        
        merged_config = {**default_config, **(config or {})}
        super().__init__("rsi_strategy", merged_config)
    
    def get_required_periods(self) -> int:
        """Need RSI period + confirmation + SMA period"""
        return max(
            self.config['rsi_period'] + self.config['confirmation_period'],
            self.config['sma_period'] if self.config['use_sma_filter'] else 0
        ) + 5
    
    def analyze(self, df: pd.DataFrame, ticker: str, interval: str) -> Optional[Dict]:
        """Analyze for RSI signals"""
        
        df = self.prepare_dataframe(df)
        
        if len(df) < self.get_required_periods():
            self.logger.debug(f"Insufficient data for {ticker}")
            return None
        
        # Calculate RSI
        df['rsi'] = rsi(df['close'], self.config['rsi_period'])
        
        # Calculate SMA if filter is enabled
        if self.config['use_sma_filter']:
            df['sma'] = sma(df['close'], self.config['sma_period'])
        
        # Get latest values
        latest = df.iloc[-1]
        previous = df.iloc[-2]
        
        # Check for valid RSI
        if pd.isna(latest['rsi']):
            return None
        
        signal = None
        
        # Buy Signal: RSI crosses above oversold threshold
        if (previous['rsi'] <= self.config['oversold_threshold'] and 
            latest['rsi'] > self.config['oversold_threshold']):
            
            # Apply SMA filter if enabled
            if self.config['use_sma_filter']:
                if pd.isna(latest['sma']) or latest['close'] < latest['sma']:
                    self.logger.debug(
                        f"{ticker}: RSI oversold but price below SMA - skipping"
                    )
                    return None
            
            signal = self._generate_buy_signal(df, latest)
        
        # Sell Signal: RSI crosses below overbought threshold
        elif (previous['rsi'] >= self.config['overbought_threshold'] and 
              latest['rsi'] < self.config['overbought_threshold']):
            
            signal = self._generate_sell_signal(df, latest)
        
        if signal and not self.validate_signal(signal):
            return None
        
        if signal:
            signal['riskScore'] = self.calculate_risk_score(signal)
        
        return signal
    
    def _generate_buy_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate buy signal"""
        
        price = latest['close']
        
        # Stop loss: Below recent swing low
        lookback = min(20, len(df))
        recent_low = df['low'].tail(lookback).min()
        stop_loss = recent_low * 0.98  # 2% buffer
        
        # Target: Based on risk-reward ratio
        risk = price - stop_loss
        target = price + (risk * 2.5)  # 2.5:1 RR
        
        # Calculate confidence
        confidence = 65  # Base confidence
        
        # Higher confidence if RSI was deeply oversold
        if df['rsi'].iloc[-2] < 25:
            confidence += 10
        elif df['rsi'].iloc[-2] < 20:
            confidence += 15
        
        # Check for RSI divergence (price making lower lows but RSI making higher lows)
        divergence = self._check_bullish_divergence(df)
        if divergence:
            confidence += 10
        
        confidence = min(confidence, 90)
        
        return {
            'type': 'buy',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"RSI crossed above oversold threshold ({self.config['oversold_threshold']}). "
                f"Current RSI: {latest['rsi']:.2f}. "
                f"{'Bullish divergence detected. ' if divergence else ''}"
                f"Price above 50 SMA." if self.config['use_sma_filter'] else ""
            ),
            'indicators': {
                'rsi': round(latest['rsi'], 2),
                'rsi_previous': round(df['rsi'].iloc[-2], 2),
                'sma': round(latest['sma'], 2) if 'sma' in latest else None,
                'divergence': divergence,
            }
        }
    
    def _generate_sell_signal(self, df: pd.DataFrame, latest: pd.Series) -> Dict:
        """Generate sell signal"""
        
        price = latest['close']
        
        # Stop loss: Above recent swing high
        lookback = min(20, len(df))
        recent_high = df['high'].tail(lookback).max()
        stop_loss = recent_high * 1.02  # 2% buffer
        
        # Target: Conservative exit
        risk = stop_loss - price
        target = price - (risk * 2)
        
        confidence = 75  # Sell signals generally more reliable
        
        # Higher confidence if RSI was extremely overbought
        if df['rsi'].iloc[-2] > 80:
            confidence += 10
        
        confidence = min(confidence, 95)
        
        return {
            'type': 'sell',
            'price': round(price, 2),
            'target': round(target, 2),
            'stopLoss': round(stop_loss, 2),
            'confidence': confidence,
            'reasoning': (
                f"RSI crossed below overbought threshold ({self.config['overbought_threshold']}). "
                f"Current RSI: {latest['rsi']:.2f}. Exit signal."
            ),
            'indicators': {
                'rsi': round(latest['rsi'], 2),
                'rsi_previous': round(df['rsi'].iloc[-2], 2),
            }
        }
    
    def _check_bullish_divergence(self, df: pd.DataFrame, lookback: int = 14) -> bool:
        """
        Check for bullish divergence
        Price making lower lows but RSI making higher lows
        """
        if len(df) < lookback:
            return False
        
        recent_df = df.tail(lookback)
        
        # Find price lows
        price_lows = recent_df['low'].nsmallest(2)
        if len(price_lows) < 2:
            return False
        
        # Check if price is making lower lows
        if price_lows.iloc[0] >= price_lows.iloc[1]:
            return False
        
        # Get corresponding RSI values
        rsi_at_lows = recent_df.loc[price_lows.index, 'rsi']
        
        # Check if RSI is making higher lows (divergence)
        if len(rsi_at_lows) >= 2 and rsi_at_lows.iloc[0] < rsi_at_lows.iloc[1]:
            return True
        
        return False