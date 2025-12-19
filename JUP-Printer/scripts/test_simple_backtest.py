"""
Step 3: Test a simple backtest run with minimal data.
This script runs a quick backtest on a small subset to verify the engine works.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import pandas as pd
from src.backtest.engine import BacktestEngine
from src.features.cache import load_cached_features, compute_and_cache_features
from src.strategies.quad_stoch_atr_trail import quad_stoch_atr_trail_strategy


def main():
    parser = argparse.ArgumentParser(description="Test simple backtest on subset of data")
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
        "--sample_size",
        type=int,
        default=10000,
        help="Number of rows to test with (default: 10000 = ~7 days)"
    )
    parser.add_argument(
        "--capital",
        type=float,
        default=10000.0,
        help="Initial capital"
    )
    parser.add_argument(
        "--fee_bps",
        type=float,
        default=4.0,
        help="Trading fee in basis points"
    )
    
    args = parser.parse_args()
    
    data_path = Path(args.data)
    features_path = Path(args.features)
    
    if not data_path.exists():
        print(f"Error: Data file not found: {data_path}")
        print("Please run smoke_test.py first.")
        return
    
    # Load or compute features
    if features_path.exists():
        print(f"Loading cached features from {features_path}...")
        df = load_cached_features(features_path)
    else:
        print(f"Features not found. Computing features...")
        df_base = pd.read_parquet(data_path)
        df = compute_and_cache_features(df_base, features_path)
    
    print(f"Loaded {len(df):,} rows")
    
    # Take a sample for quick testing
    if len(df) > args.sample_size:
        print(f"\nUsing sample of {args.sample_size:,} rows for quick test...")
        df_sample = df.iloc[:args.sample_size].copy()
    else:
        df_sample = df.copy()
        print(f"\nUsing all {len(df_sample):,} rows")
    
    print(f"Sample date range: {df_sample.index.min()} to {df_sample.index.max()}")
    
    # Simple strategy parameters for testing
    strategy_params = {
        'stoch_k1': 9,
        'stoch_k2': 50,
        'stoch_k3': 250,
        'stoch_k4': 750,
        'oversold': 5.0,
        'overbought': 95.0,
        'atr_length': 14,
        'atr_mult': 3.0,
        'activation_threshold_pct': None
    }
    
    print("\n" + "=" * 60)
    print("Running Simple Backtest")
    print("=" * 60)
    print(f"Strategy: Quad-Stoch + ATR Trailing Stop")
    print(f"Parameters:")
    for key, value in strategy_params.items():
        print(f"  {key}: {value}")
    
    # Initialize engine
    engine = BacktestEngine(
        data=df_sample,
        initial_capital=args.capital,
        fee_bps=args.fee_bps
    )
    
    print(f"\nRunning backtest on {len(df_sample):,} candles...")
    try:
        result = engine.run(quad_stoch_atr_trail_strategy, strategy_params)
        
        # Print results
        print("\n" + "=" * 60)
        print("BACKTEST RESULTS")
        print("=" * 60)
        print(f"Initial Capital: ${args.capital:,.2f}")
        print(f"Final Capital: ${args.capital * (1 + result.total_return/100):,.2f}")
        print(f"Total Return: {result.total_return:.2f}%")
        print(f"Max Drawdown: {result.max_drawdown:.2f}%")
        print(f"Total Trades: {result.total_trades}")
        
        if result.total_trades > 0:
            print(f"Winning Trades: {result.winning_trades}")
            print(f"Losing Trades: {result.losing_trades}")
            print(f"Win Rate: {result.win_rate:.2%}")
            print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
            
            # Show first few trades
            print(f"\nFirst 5 trades:")
            for i, trade in enumerate(result.trades[:5], 1):
                print(f"  {i}. {trade.side.value.upper()} | "
                      f"Entry: ${trade.entry_price:.4f} @ {trade.entry_time} | "
                      f"Exit: ${trade.exit_price:.4f} @ {trade.exit_time} | "
                      f"PnL: ${trade.pnl:.2f} ({trade.pnl_pct:.2f}%) | "
                      f"Reason: {trade.exit_reason}")
        else:
            print("\n⚠ No trades executed. This could mean:")
            print("  - Entry conditions were never met")
            print("  - Indicators had insufficient data (NaN values)")
            print("  - Strategy parameters too restrictive")
        
        print("\n" + "=" * 60)
        print("✓ Simple backtest test passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Backtest failed: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()

