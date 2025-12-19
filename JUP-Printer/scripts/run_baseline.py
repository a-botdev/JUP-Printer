"""
Run a baseline backtest with a known configuration.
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
    parser = argparse.ArgumentParser(description="Run baseline backtest")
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
        help="Path to features Parquet file (will compute if missing)"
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
        print("Please run smoke_test.py first to process the ZIP files.")
        return
    
    # Load or compute features
    if features_path.exists():
        print(f"Loading cached features from {features_path}...")
        df = load_cached_features(features_path)
    else:
        print(f"Features not found. Computing features...")
        df = pd.read_parquet(data_path)
        df = compute_and_cache_features(df, features_path)
    
    print(f"\nLoaded {len(df):,} rows with {len(df.columns)} columns")
    
    # Baseline strategy parameters
    strategy_params = {
        'stoch_k1': 9,
        'stoch_k2': 50,
        'stoch_k3': 250,
        'stoch_k4': 750,
        'oversold': 5.0,
        'overbought': 95.0,
        'atr_length': 14,
        'atr_mult': 3.0,
        'activation_threshold_pct': None  # No activation threshold for baseline
    }
    
    print("\nBaseline strategy parameters:")
    for key, value in strategy_params.items():
        print(f"  {key}: {value}")
    
    # Initialize engine
    engine = BacktestEngine(
        data=df,
        initial_capital=args.capital,
        fee_bps=args.fee_bps
    )
    
    print(f"\nRunning backtest...")
    result = engine.run(quad_stoch_atr_trail_strategy, strategy_params)
    
    # Print results
    print("\n" + "=" * 60)
    print("BACKTEST RESULTS")
    print("=" * 60)
    print(f"Total Return: {result.total_return:.2f}%")
    print(f"Max Drawdown: {result.max_drawdown:.2f}%")
    print(f"Total Trades: {result.total_trades}")
    print(f"Winning Trades: {result.winning_trades}")
    print(f"Losing Trades: {result.losing_trades}")
    print(f"Win Rate: {result.win_rate:.2%}")
    print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
    
    if result.total_trades > 0:
        avg_win = sum(t.pnl for t in result.trades if t.pnl > 0) / result.winning_trades if result.winning_trades > 0 else 0
        avg_loss = sum(t.pnl for t in result.trades if t.pnl <= 0) / result.losing_trades if result.losing_trades > 0 else 0
        print(f"Avg Win: ${avg_win:.2f}")
        print(f"Avg Loss: ${avg_loss:.2f}")
        if avg_loss != 0:
            print(f"Win/Loss Ratio: {abs(avg_win / avg_loss):.2f}")
    
    print("=" * 60)


if __name__ == "__main__":
    main()

