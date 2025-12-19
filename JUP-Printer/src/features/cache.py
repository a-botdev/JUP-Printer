"""
Feature caching: precompute indicators and store in Parquet for fast access.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Set, Dict, Optional
from src.features.indicators import (
    stoch_k, atr, sma, find_divergence, ema, rsi, 
    bollinger_bands, volume_sma, volume_ratio, macd, cci
)


def compute_and_cache_features(
    df: pd.DataFrame,
    output_path: Path,
    stoch_lengths: Optional[Set[int]] = None,
    atr_lengths: Optional[Set[int]] = None,
    divergence_lookbacks: Optional[Set[int]] = None,
    compute_divergence: bool = True,
    extended_stoch: bool = True,
    extended_atr: bool = True,
    rsi_lengths: Optional[Set[int]] = None,
    ema_lengths: Optional[Set[int]] = None,
    bb_lengths: Optional[Set[int]] = None,
    compute_macd: bool = True,
    compute_cci: bool = True,
    compute_volume: bool = True
) -> pd.DataFrame:
    """
    Compute indicators for all specified parameter combinations and cache to Parquet.
    
    Pre-computes a wide range of indicator combinations for maximum backtest speed.
    Once computed, these features can be reused across millions of strategy tests.
    
    Args:
        df: DataFrame with OHLCV data (must have open, high, low, close, volume)
        output_path: Path to save cached features
        stoch_lengths: Set of stochastic lengths to compute (default: extended range)
        atr_lengths: Set of ATR lengths to compute (default: extended range)
        divergence_lookbacks: Set of divergence lookback windows to pre-compute (default: {10, 20, 30, 40, 50})
        compute_divergence: Whether to pre-compute divergence signals (default: True)
        extended_stoch: If True, computes wider range of stochastic lengths for parameter search
        extended_atr: If True, computes wider range of ATR lengths for parameter search
    
    Returns:
        DataFrame with original OHLCV + computed indicator columns
    """
    if stoch_lengths is None:
        if extended_stoch:
            # Extended range for parameter search: covers common ranges from Pine Script
            stoch_lengths = {
                5, 6, 7, 8, 9, 10, 11, 12, 13, 14,  # Fast stoch (5-14)
                20, 30, 40, 50, 60, 70, 80, 90,  # Medium stoch (20-90)
                100, 150, 200, 250, 300, 350, 400, 450,  # Slow stoch (100-450)
                500, 600, 700, 750, 800, 900, 1000, 1100, 1200  # Very slow stoch (500-1200)
            }
        else:
            stoch_lengths = {9, 50, 250, 750}  # Minimal set
    
    if atr_lengths is None:
        if extended_atr:
            # Extended range for parameter search
            atr_lengths = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}
        else:
            atr_lengths = {3, 7, 14}  # Minimal set
    
    if divergence_lookbacks is None:
        divergence_lookbacks = {10, 15, 20, 25, 30, 35, 40, 45, 50}
    
    # RSI lengths (common values: 7, 9, 14, 21)
    if rsi_lengths is None:
        rsi_lengths = {7, 9, 14, 21}
    
    # EMA lengths (common values for trend following)
    if ema_lengths is None:
        ema_lengths = {9, 12, 21, 26, 50, 100, 200}
    
    # Bollinger Band lengths (common: 20, 21)
    if bb_lengths is None:
        bb_lengths = {20, 21}
    
    print(f"Computing features...")
    print(f"  Stochastic lengths: {sorted(stoch_lengths)}")
    print(f"  ATR lengths: {sorted(atr_lengths)}")
    if compute_divergence:
        print(f"  Divergence lookbacks: {sorted(divergence_lookbacks)}")
    print(f"  RSI lengths: {sorted(rsi_lengths)}")
    print(f"  EMA lengths: {sorted(ema_lengths)}")
    print(f"  Bollinger Band lengths: {sorted(bb_lengths)}")
    
    # Start with original data
    result = df.copy()
    
    # Compute stochastic for all lengths
    for length in sorted(stoch_lengths):
        col_name = f'stoch_k_{length}'
        print(f"  Computing {col_name}...")
        result[col_name] = stoch_k(result['close'], result['high'], result['low'], length)
    
    # Compute ATR for all lengths
    for length in sorted(atr_lengths):
        col_name = f'atr_{length}'
        print(f"  Computing {col_name}...")
        result[col_name] = atr(result['high'], result['low'], result['close'], length)
    
    # Pre-compute divergence signals for common combinations
    if compute_divergence:
        print(f"\n  Pre-computing divergence signals...")
        # Pre-compute for multiple stochastic lengths (most commonly used)
        stoch_cols_for_divergence = ['stoch_k_9', 'stoch_k_5', 'stoch_k_7', 'stoch_k_10', 'stoch_k_14']
        
        for stoch_col in stoch_cols_for_divergence:
            if stoch_col in result.columns:
                price_series = result['close']
                indicator_series = result[stoch_col]
                
                for lookback in sorted(divergence_lookbacks):
                    col_name = f'divergence_{lookback}_{stoch_col}'
                    print(f"    Computing {col_name}...")
                    result[col_name] = find_divergence(price_series, indicator_series, lookback)
            else:
                print(f"    Skipping {stoch_col} (not computed)")
    
    # Compute RSI for all lengths
    print(f"\n  Computing RSI indicators...")
    for length in sorted(rsi_lengths):
        col_name = f'rsi_{length}'
        print(f"    Computing {col_name}...")
        result[col_name] = rsi(result['close'], length)
    
    # Compute EMA for all lengths
    print(f"\n  Computing EMA indicators...")
    for length in sorted(ema_lengths):
        col_name = f'ema_{length}'
        print(f"    Computing {col_name}...")
        result[col_name] = ema(result['close'], length)
    
    # Compute Bollinger Bands
    print(f"\n  Computing Bollinger Bands...")
    for length in sorted(bb_lengths):
        bb = bollinger_bands(result['close'], length)
        result[f'bb_upper_{length}'] = bb['bb_upper']
        result[f'bb_middle_{length}'] = bb['bb_middle']
        result[f'bb_lower_{length}'] = bb['bb_lower']
        print(f"    Computed Bollinger Bands for length {length}")
    
    # Compute MACD (standard parameters)
    if compute_macd:
        print(f"\n  Computing MACD...")
        macd_df = macd(result['close'])
        result['macd'] = macd_df['macd']
        result['macd_signal'] = macd_df['macd_signal']
        result['macd_histogram'] = macd_df['macd_histogram']
        print(f"    Computed MACD (12, 26, 9)")
    
    # Compute CCI (common lengths: 14, 20)
    if compute_cci:
        print(f"\n  Computing CCI...")
        for length in [14, 20]:
            col_name = f'cci_{length}'
            print(f"    Computing {col_name}...")
            result[col_name] = cci(result['high'], result['low'], result['close'], length)
    
    # Compute volume indicators
    if compute_volume:
        print(f"\n  Computing volume indicators...")
        # Volume SMA for common lengths
        for length in [10, 20, 50]:
            col_name = f'volume_sma_{length}'
            print(f"    Computing {col_name}...")
            result[col_name] = volume_sma(result['volume'], length)
        
        # Volume ratio (short/long)
        result['volume_ratio_10_20'] = volume_ratio(result['volume'], 10, 20)
        result['volume_ratio_10_50'] = volume_ratio(result['volume'], 10, 50)
        print(f"    Computed volume ratios")
    
    # Save to Parquet
    output_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"\nSaving cached features to {output_path}...")
    result.to_parquet(output_path, compression='snappy', index=True)
    
    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"Saved {len(result):,} rows, {len(result.columns)} columns")
    print(f"File size: {file_size_mb:.2f} MB")
    
    return result


def load_cached_features(features_path: Path) -> pd.DataFrame:
    """Load precomputed features from Parquet."""
    return pd.read_parquet(features_path)


def get_indicator_column(df: pd.DataFrame, indicator: str, param: int) -> pd.Series:
    """Get a specific indicator column by name and parameter."""
    col_name = f"{indicator}_{param}"
    if col_name not in df.columns:
        raise ValueError(f"Indicator column {col_name} not found. Available: {[c for c in df.columns if indicator in c]}")
    return df[col_name]


