"""
Analyze indicator ranges and trade execution frequency.

This script helps identify:
1. Actual ranges of each indicator in the data
2. How often indicators hit extreme values
3. What ranges actually trigger trades
4. Optimal parameter ranges for backtesting
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import pandas as pd
import numpy as np
from src.features.cache import load_cached_features
from src.backtest.engine import BacktestEngine
from src.strategies.quad_stoch_atr_trail import quad_stoch_atr_trail_strategy


def analyze_indicator_stats(df: pd.DataFrame, indicator_col: str) -> dict:
    """Analyze statistics for a single indicator column."""
    if indicator_col not in df.columns:
        return None
    
    series = df[indicator_col].dropna()
    if len(series) == 0:
        return None
    
    stats = {
        'column': indicator_col,
        'count': len(series),
        'min': float(series.min()),
        'max': float(series.max()),
        'mean': float(series.mean()),
        'median': float(series.median()),
        'std': float(series.std()),
        'p1': float(series.quantile(0.01)),
        'p5': float(series.quantile(0.05)),
        'p10': float(series.quantile(0.10)),
        'p25': float(series.quantile(0.25)),
        'p75': float(series.quantile(0.75)),
        'p90': float(series.quantile(0.90)),
        'p95': float(series.quantile(0.95)),
        'p99': float(series.quantile(0.99)),
    }
    
    return stats


def test_indicator_thresholds(df: pd.DataFrame, indicator_col: str, thresholds: list, 
                               direction: str = 'below') -> dict:
    """
    Test how often an indicator crosses thresholds.
    
    Args:
        df: DataFrame with indicator data
        indicator_col: Column name of indicator
        thresholds: List of threshold values to test
        direction: 'below' (for oversold) or 'above' (for overbought)
    
    Returns:
        Dictionary with threshold -> percentage of time indicator is at that level
    """
    if indicator_col not in df.columns:
        return None
    
    series = df[indicator_col].dropna()
    if len(series) == 0:
        return None
    
    results = {}
    total = len(series)
    
    for threshold in thresholds:
        if direction == 'below':
            count = (series < threshold).sum()
        else:  # above
            count = (series > threshold).sum()
        
        pct = (count / total) * 100
        results[threshold] = {
            'count': int(count),
            'percentage': float(pct)
        }
    
    return results


def test_trade_execution_at_thresholds(
    df: pd.DataFrame,
    indicator_col: str,
    thresholds: list,
    direction: str,
    other_params: dict
) -> dict:
    """
    Test if trades actually execute at different indicator thresholds.
    
    Runs mini backtests to see if trades trigger at each threshold.
    """
    results = {}
    
    # Use a sample of data for faster testing (first 10% or 50k rows)
    sample_size = min(50000, len(df) // 10)
    test_df = df.head(sample_size).copy()
    
    for threshold in thresholds:
        # Create strategy params with this threshold
        params = other_params.copy()
        
        if direction == 'oversold':
            params['oversold'] = threshold
            # Set overbought high so we only test oversold
            params['overbought'] = 99.0
        else:  # overbought
            params['overbought'] = threshold
            # Set oversold low so we only test overbought
            params['oversold'] = 1.0
        
        # Run mini backtest
        try:
            engine = BacktestEngine(
                test_df,
                initial_capital=10000,
                leverage=1.0,
                max_position_size=None
            )
            
            engine.run(quad_stoch_atr_trail_strategy, params, show_progress=False)
            
            results[threshold] = {
                'trades': len(engine.trades),
                'executed': len(engine.trades) > 0
            }
        except Exception as e:
            results[threshold] = {
                'trades': 0,
                'executed': False,
                'error': str(e)
            }
    
    return results


def analyze_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Analyze all indicator columns and return summary DataFrame."""
    indicator_cols = [c for c in df.columns if any(ind in c.lower() for ind in 
                      ['stoch', 'atr', 'rsi', 'ema', 'bb_', 'macd', 'cci', 'volume', 'divergence'])]
    
    stats_list = []
    for col in sorted(indicator_cols):
        stats = analyze_indicator_stats(df, col)
        if stats:
            stats_list.append(stats)
    
    return pd.DataFrame(stats_list)


def main():
    parser = argparse.ArgumentParser(description="Analyze indicator ranges and trade execution")
    parser.add_argument(
        "--features",
        type=str,
        default="data/processed/JUPUSDT_1m_features.parquet",
        help="Path to features Parquet file"
    )
    parser.add_argument(
        "--sample",
        type=float,
        default=1.0,
        help="Sample fraction of data to analyze (0.1 = 10%%, default: 1.0 = 100%%)"
    )
    parser.add_argument(
        "--test-execution",
        action="store_true",
        help="Test actual trade execution at different thresholds (slower)"
    )
    
    args = parser.parse_args()
    
    features_path = Path(args.features)
    if not features_path.exists():
        print(f"Error: Features file not found: {features_path}")
        print("Please run test_features.py first to compute features.")
        return
    
    print("=" * 80)
    print("INDICATOR RANGE ANALYSIS")
    print("=" * 80)
    
    # Load features
    print(f"\nLoading features from {features_path}...")
    df = load_cached_features(features_path)
    print(f"✓ Loaded {len(df):,} rows, {len(df.columns)} columns")
    
    # Sample data if requested
    if args.sample < 1.0:
        sample_size = int(len(df) * args.sample)
        df = df.head(sample_size)
        print(f"Using sample: {len(df):,} rows ({args.sample*100:.1f}%%)")
    
    # Analyze all indicators
    print("\n" + "=" * 80)
    print("INDICATOR STATISTICS")
    print("=" * 80)
    
    stats_df = analyze_all_indicators(df)
    print(f"\nAnalyzed {len(stats_df)} indicator columns\n")
    
    # Group by indicator type
    indicator_types = {
        'Stochastic': [c for c in stats_df['column'] if 'stoch_k' in c],
        'ATR': [c for c in stats_df['column'] if 'atr_' in c],
        'RSI': [c for c in stats_df['column'] if 'rsi_' in c],
        'EMA': [c for c in stats_df['column'] if 'ema_' in c],
        'Bollinger Bands': [c for c in stats_df['column'] if 'bb_' in c],
        'MACD': [c for c in stats_df['column'] if 'macd' in c],
        'CCI': [c for c in stats_df['column'] if 'cci_' in c],
        'Volume': [c for c in stats_df['column'] if 'volume' in c],
        'Divergence': [c for c in stats_df['column'] if 'divergence' in c],
    }
    
    # Print summary for each indicator type
    for ind_type, cols in indicator_types.items():
        if not cols:
            continue
        
        print(f"\n{ind_type} ({len(cols)} indicators):")
        print("-" * 80)
        type_stats = stats_df[stats_df['column'].isin(cols)]
        
        for _, row in type_stats.iterrows():
            print(f"  {row['column']:30s} | "
                  f"Range: [{row['min']:8.2f}, {row['max']:8.2f}] | "
                  f"Mean: {row['mean']:8.2f} | "
                  f"P5-P95: [{row['p5']:6.2f}, {row['p95']:6.2f}]")
    
    # Test extreme value frequency
    print("\n" + "=" * 80)
    print("EXTREME VALUE ANALYSIS")
    print("=" * 80)
    
    # Test Stochastic oversold/overbought thresholds
    print("\n1. Stochastic %K (stoch_k_9) - Oversold thresholds:")
    print("-" * 80)
    stoch_col = 'stoch_k_9'
    if stoch_col in df.columns:
        oversold_thresholds = [1, 2, 3, 4, 5, 7, 10, 15, 20]
        oversold_results = test_indicator_thresholds(df, stoch_col, oversold_thresholds, 'below')
        if oversold_results:
            print(f"{'Threshold':<12} {'Count':<12} {'Percentage':<12} {'Interpretation'}")
            for threshold in oversold_thresholds:
                r = oversold_results[threshold]
                interp = "Very rare" if r['percentage'] < 0.1 else \
                         "Rare" if r['percentage'] < 1.0 else \
                         "Occasional" if r['percentage'] < 5.0 else \
                         "Common" if r['percentage'] < 20.0 else "Very common"
                print(f"{threshold:<12} {r['count']:<12} {r['percentage']:>10.2f}%%  {interp}")
    
    print("\n2. Stochastic %K (stoch_k_9) - Overbought thresholds:")
    print("-" * 80)
    if stoch_col in df.columns:
        overbought_thresholds = [80, 85, 90, 92, 95, 97, 98, 99]
        overbought_results = test_indicator_thresholds(df, stoch_col, overbought_thresholds, 'above')
        if overbought_results:
            print(f"{'Threshold':<12} {'Count':<12} {'Percentage':<12} {'Interpretation'}")
            for threshold in overbought_thresholds:
                r = overbought_results[threshold]
                interp = "Very rare" if r['percentage'] < 0.1 else \
                         "Rare" if r['percentage'] < 1.0 else \
                         "Occasional" if r['percentage'] < 5.0 else \
                         "Common" if r['percentage'] < 20.0 else "Very common"
                print(f"{threshold:<12} {r['count']:<12} {r['percentage']:>10.2f}%%  {interp}")
    
    # Test RSI thresholds
    print("\n3. RSI (rsi_14) - Oversold thresholds:")
    print("-" * 80)
    rsi_col = 'rsi_14'
    if rsi_col in df.columns:
        rsi_oversold = [20, 25, 30, 35, 40]
        rsi_results = test_indicator_thresholds(df, rsi_col, rsi_oversold, 'below')
        if rsi_results:
            print(f"{'Threshold':<12} {'Count':<12} {'Percentage':<12} {'Interpretation'}")
            for threshold in rsi_oversold:
                r = rsi_results[threshold]
                interp = "Very rare" if r['percentage'] < 0.1 else \
                         "Rare" if r['percentage'] < 1.0 else \
                         "Occasional" if r['percentage'] < 5.0 else \
                         "Common" if r['percentage'] < 20.0 else "Very common"
                print(f"{threshold:<12} {r['count']:<12} {r['percentage']:>10.2f}%%  {interp}")
    
    print("\n4. RSI (rsi_14) - Overbought thresholds:")
    print("-" * 80)
    if rsi_col in df.columns:
        rsi_overbought = [60, 65, 70, 75, 80]
        rsi_results = test_indicator_thresholds(df, rsi_col, rsi_overbought, 'above')
        if rsi_results:
            print(f"{'Threshold':<12} {'Count':<12} {'Percentage':<12} {'Interpretation'}")
            for threshold in rsi_overbought:
                r = rsi_results[threshold]
                interp = "Very rare" if r['percentage'] < 0.1 else \
                         "Rare" if r['percentage'] < 1.0 else \
                         "Occasional" if r['percentage'] < 5.0 else \
                         "Common" if r['percentage'] < 20.0 else "Very common"
                print(f"{threshold:<12} {r['count']:<12} {r['percentage']:>10.2f}%%  {interp}")
    
    # Test trade execution if requested
    if args.test_execution:
        print("\n" + "=" * 80)
        print("TRADE EXECUTION TESTING")
        print("=" * 80)
        print("\nTesting if trades actually execute at different Stochastic thresholds...")
        print("(This may take a few minutes)")
        
        base_params = {
            'stoch_k1': 9,
            'stoch_k2': 50,
            'stoch_k3': 250,
            'stoch_k4': 750,
            'atr_length': 14,
            'atr_mult': 3.0
        }
        
        # Test oversold thresholds
        print("\nTesting oversold thresholds:")
        oversold_test = [5, 7, 10, 15, 20]
        execution_results = test_trade_execution_at_thresholds(
            df, stoch_col, oversold_test, 'oversold', base_params
        )
        
        print(f"{'Threshold':<12} {'Trades Executed':<18} {'Count'}")
        print("-" * 50)
        for threshold in oversold_test:
            r = execution_results[threshold]
            executed_str = "YES" if r['executed'] else "NO"
            count = r.get('trades', 0)
            print(f"{threshold:<12} {executed_str:<18} {count}")
    
    # Recommendations
    print("\n" + "=" * 80)
    print("RECOMMENDATIONS FOR PARAMETER SEARCH")
    print("=" * 80)
    
    print("\nBased on the analysis above, here are suggested parameter ranges:")
    print("\n1. Stochastic Oversold:")
    if stoch_col in df.columns and oversold_results:
        # Find thresholds that occur 0.5% to 10% of the time
        good_thresholds = [t for t in oversold_thresholds 
                          if 0.5 <= oversold_results[t]['percentage'] <= 10.0]
        if good_thresholds:
            print(f"   Recommended range: {min(good_thresholds)} to {max(good_thresholds)}")
        else:
            print(f"   Consider: 5 to 15 (adjust based on your strategy needs)")
    
    print("\n2. Stochastic Overbought:")
    if stoch_col in df.columns and overbought_results:
        good_thresholds = [t for t in overbought_thresholds 
                          if 0.5 <= overbought_results[t]['percentage'] <= 10.0]
        if good_thresholds:
            print(f"   Recommended range: {min(good_thresholds)} to {max(good_thresholds)}")
        else:
            print(f"   Consider: 85 to 95 (adjust based on your strategy needs)")
    
    print("\n3. RSI Oversold:")
    if rsi_col in df.columns:
        print(f"   Recommended range: 25 to 35")
    
    print("\n4. RSI Overbought:")
    if rsi_col in df.columns:
        print(f"   Recommended range: 65 to 75")
    
    print("\n" + "=" * 80)
    print("Analysis complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
