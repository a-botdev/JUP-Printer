"""
Feature caching: precompute indicators and store in Parquet for fast access.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Set, Dict, Optional
from src.features.indicators import stoch_k, atr, sma, find_divergence


def compute_and_cache_features(
    df: pd.DataFrame,
    output_path: Path,
    stoch_lengths: Optional[Set[int]] = None,
    atr_lengths: Optional[Set[int]] = None,
    divergence_lookbacks: Optional[Set[int]] = None,
    compute_divergence: bool = True,
    extended_stoch: bool = True,
    extended_atr: bool = True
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
    
    print(f"Computing features...")
    print(f"  Stochastic lengths: {sorted(stoch_lengths)}")
    print(f"  ATR lengths: {sorted(atr_lengths)}")
    if compute_divergence:
        print(f"  Divergence lookbacks: {sorted(divergence_lookbacks)}")
    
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


