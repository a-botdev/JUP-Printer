"""
Technical indicators matching TradingView/Pine Script behavior.
"""
import numpy as np
import pandas as pd
from typing import Union


def sma(x: pd.Series, n: int) -> pd.Series:
    """Simple Moving Average."""
    return x.rolling(window=n, min_periods=n).mean()


def stoch_k(close: pd.Series, high: pd.Series, low: pd.Series, length: int) -> pd.Series:
    """
    Stochastic %K (raw) matching TradingView's stoch() function.
    
    %K = 100 * (close - lowest_low) / (highest_high - lowest_low)
    where lowest_low and highest_high are over the last 'length' periods.
    """
    lowest_low = low.rolling(window=length, min_periods=length).min()
    highest_high = high.rolling(window=length, min_periods=length).max()
    
    denominator = highest_high - lowest_low
    # Avoid division by zero
    denominator = denominator.replace(0, np.nan)
    
    stoch = 100.0 * (close - lowest_low) / denominator
    return stoch


def atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int) -> pd.Series:
    """
    Average True Range (Wilder's smoothing method).
    
    TR = max(high - low, abs(high - prev_close), abs(low - prev_close))
    ATR = Wilder's smoothing of TR over 'length' periods
    """
    prev_close = close.shift(1)
    
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    # Wilder's smoothing: RMA (rolling moving average with alpha = 1/length)
    # This is equivalent to: ATR = (prev_ATR * (length - 1) + TR) / length
    atr_values = tr.ewm(alpha=1.0/length, adjust=False, min_periods=length).mean()
    
    return atr_values


def stoch_d(stoch_k: pd.Series, smooth_k: int) -> pd.Series:
    """
    Stochastic %D (smoothed %K).
    Typically smooth_k=3 for %D.
    """
    return sma(stoch_k, smooth_k)


def find_divergence(
    price: pd.Series,
    indicator: pd.Series,
    lookback: int,
    min_bars: int = 5
) -> pd.Series:
    """
    Find bullish/bearish divergence patterns (vectorized version).
    
    Bullish divergence: price makes lower low, indicator makes higher low
    Bearish divergence: price makes higher high, indicator makes lower high
    
    Returns: +1 for bullish, -1 for bearish, 0 for no divergence
    """
    result = pd.Series(0, index=price.index, dtype='int8')
    
    if len(price) < lookback + min_bars:
        return result
    
    # Convert to numpy arrays for faster computation
    price_arr = price.values
    indicator_arr = indicator.values
    result_arr = result.values
    
    # Use rolling windows to find local minima/maxima
    # For each position, check if current bar is an extreme in the lookback window
    for i in range(lookback, len(price_arr)):
        # Get window indices
        window_start = i - lookback
        window_end = i + 1
        
        # Skip if not enough data or NaN values
        if window_start < 0 or pd.isna(price_arr[i]) or pd.isna(indicator_arr[i]):
            continue
        
        window_price = price_arr[window_start:window_end]
        window_indicator = indicator_arr[window_start:window_end]
        
        # Skip if any NaN in window
        if np.isnan(window_price).any() or np.isnan(window_indicator).any():
            continue
        
        current_price = price_arr[i]
        current_indicator = indicator_arr[i]
        
        # Find minimum and maximum in window
        price_min_idx = np.argmin(window_price)
        price_max_idx = np.argmax(window_price)
        
        # Check if current bar is the minimum (bullish divergence candidate)
        if price_min_idx == len(window_price) - 1:  # Current bar is the low
            # Get previous minimum (excluding current bar)
            if len(window_price) > 1:
                prev_window_price = window_price[:-1]
                prev_window_indicator = window_indicator[:-1]
                
                if len(prev_window_price) >= min_bars:
                    prev_price_min = np.min(prev_window_price)
                    prev_indicator_min = np.min(prev_window_indicator)
                    
                    # Bullish divergence: price lower low, indicator higher low
                    if current_price < prev_price_min and current_indicator > prev_indicator_min:
                        result_arr[i] = 1
        
        # Check if current bar is the maximum (bearish divergence candidate)
        if price_max_idx == len(window_price) - 1:  # Current bar is the high
            # Get previous maximum (excluding current bar)
            if len(window_price) > 1:
                prev_window_price = window_price[:-1]
                prev_window_indicator = window_indicator[:-1]
                
                if len(prev_window_price) >= min_bars:
                    prev_price_max = np.max(prev_window_price)
                    prev_indicator_max = np.max(prev_window_indicator)
                    
                    # Bearish divergence: price higher high, indicator lower high
                    if current_price > prev_price_max and current_indicator < prev_indicator_max:
                        result_arr[i] = -1
    
    return pd.Series(result_arr, index=price.index, dtype='int8')


