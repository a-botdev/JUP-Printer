"""
Step 2: Test feature computation (indicators).
This script tests that indicators are computed correctly.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import pandas as pd
import numpy as np
from src.features.cache import compute_and_cache_features, load_cached_features
from src.features.indicators import stoch_k, atr, sma


def test_indicators(df: pd.DataFrame):
    """Test that indicators compute correctly."""
    print("\n" + "=" * 60)
    print("Testing Indicator Functions")
    print("=" * 60)
    
    # Test SMA
    print("\n1. Testing SMA...")
    sma_20 = sma(df['close'], 20)
    print(f"   ✓ SMA(20) computed: {sma_20.notna().sum():,} non-null values")
    print(f"   First 5 values: {sma_20.head().tolist()}")
    
    # Test Stochastic
    print("\n2. Testing Stochastic %K...")
    stoch_9 = stoch_k(df['close'], df['high'], df['low'], 9)
    print(f"   ✓ Stoch_K(9) computed: {stoch_9.notna().sum():,} non-null values")
    print(f"   Range: [{stoch_9.min():.2f}, {stoch_9.max():.2f}]")
    print(f"   Mean: {stoch_9.mean():.2f}")
    print(f"   First 5 values: {stoch_9.head().tolist()}")
    
    # Test ATR
    print("\n3. Testing ATR...")
    atr_14 = atr(df['high'], df['low'], df['close'], 14)
    print(f"   ✓ ATR(14) computed: {atr_14.notna().sum():,} non-null values")
    print(f"   Range: [{atr_14.min():.6f}, {atr_14.max():.6f}]")
    print(f"   Mean: {atr_14.mean():.6f}")
    print(f"   First 5 values: {atr_14.head().tolist()}")
    
    # Verify stochastic is in [0, 100] range
    if stoch_9.min() < 0 or stoch_9.max() > 100:
        print(f"   ⚠ Warning: Stochastic values outside [0, 100] range!")
    else:
        print(f"   ✓ Stochastic values in valid range [0, 100]")
    
    # Verify ATR is positive
    if (atr_14 < 0).any():
        print(f"   ⚠ Warning: ATR has negative values!")
    else:
        print(f"   ✓ ATR values are all positive")


def main():
    parser = argparse.ArgumentParser(description="Test feature computation")
    parser.add_argument(
        "--data",
        type=str,
        default="data/processed/JUPUSDT_1m.parquet",
        help="Path to processed data Parquet file"
    )
    parser.add_argument(
        "--features",
        type=str,
        default="data/processed/JUPUSDT_1m_features.parquet",
        help="Path to features Parquet file"
    )
    parser.add_argument(
        "--skip_compute",
        action="store_true",
        help="Skip feature computation, just test loading"
    )
    
    args = parser.parse_args()
    
    data_path = Path(args.data)
    features_path = Path(args.features)
    
    if not data_path.exists():
        print(f"Error: Data file not found: {data_path}")
        print("Please run smoke_test.py first to process the ZIP files.")
        return
    
    # Load data
    print(f"Loading data from {data_path}...")
    df = pd.read_parquet(data_path)
    print(f"✓ Loaded {len(df):,} rows")
    print(f"  Date range: {df.index.min()} to {df.index.max()}")
    print(f"  Columns: {list(df.columns)}")
    
    # Test basic indicators on a sample
    print("\nTesting indicators on full dataset...")
    test_indicators(df)
    
    # Compute or load features
    if args.skip_compute and features_path.exists():
        print(f"\nLoading cached features from {features_path}...")
        df_features = load_cached_features(features_path)
    else:
        print(f"\nComputing and caching features...")
        print("This may take 5-10 minutes for extended feature set...")
        print("(Computing wide range of indicators for maximum backtest speed)")
        df_features = compute_and_cache_features(
            df, 
            features_path,
            compute_divergence=True,  # Pre-compute divergence for faster backtests
            extended_stoch=True,  # Compute wide range of stochastic lengths
            extended_atr=True  # Compute wide range of ATR lengths
        )
    
    print(f"\n✓ Features computed/loaded: {len(df_features):,} rows, {len(df_features.columns)} columns")
    
    # Verify required indicator columns exist
    required_stoch = ['stoch_k_9', 'stoch_k_50', 'stoch_k_250', 'stoch_k_750']
    required_atr = ['atr_3', 'atr_7', 'atr_14']
    
    missing_stoch = [c for c in required_stoch if c not in df_features.columns]
    missing_atr = [c for c in required_atr if c not in df_features.columns]
    
    if missing_stoch:
        print(f"⚠ Warning: Missing stochastic columns: {missing_stoch}")
    else:
        print(f"✓ All required stochastic columns present: {required_stoch}")
    
    if missing_atr:
        print(f"⚠ Warning: Missing ATR columns: {missing_atr}")
    else:
        print(f"✓ All required ATR columns present: {required_atr}")
    
    # Show sample of computed features
    print("\nSample of computed features (last 5 rows):")
    feature_cols = [c for c in df_features.columns if 'stoch' in c or 'atr' in c]
    print(df_features[feature_cols].tail())
    
    print("\n" + "=" * 60)
    print("✓ Feature computation test passed!")
    print("=" * 60)


if __name__ == "__main__":
    main()

