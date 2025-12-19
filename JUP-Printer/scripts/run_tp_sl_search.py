"""
Comprehensive parameter search for Take Profit / Stop Loss / Trailing Stop combinations.

This script tests different exit strategies to find optimal TP/SL/trailing stop configurations.
Designed to run overnight with progress tracking.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import json
import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm
from src.backtest.engine import BacktestEngine
from src.features.cache import load_cached_features
from src.strategies.quad_stoch_atr_trail import quad_stoch_atr_trail_strategy


def generate_tp_sl_combinations():
    """
    Generate comprehensive TP/SL/trailing stop parameter combinations.
    
    Returns list of parameter dictionaries to test.
    """
    combinations = []
    
    # Base entry parameters (using recommended ranges from analysis)
    base_entry = {
        'stoch_k1': 9,
        'stoch_k2': 50,
        'stoch_k3': 250,
        'stoch_k4': 750,
        'oversold': 5.0,  # Conservative oversold
        'overbought': 95.0,  # Conservative overbought
    }
    
    # ATR lengths to test
    atr_lengths = [7, 14, 21]
    
    # ATR multipliers for trailing stop
    atr_mults = [2.0, 2.5, 3.0, 3.5, 4.0, 5.0]
    
    # Stop loss percentages (as % of entry price)
    stop_loss_pcts = [None, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
    
    # Take profit percentages (as % of entry price)
    take_profit_pcts = [None, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 15.0]
    
    # Trailing stop activation thresholds (% move before trailing activates)
    activation_thresholds = [None, 0.5, 1.0, 1.5, 2.0]
    
    # Test combinations
    for atr_length in atr_lengths:
        for atr_mult in atr_mults:
            for stop_loss_pct in stop_loss_pcts:
                for take_profit_pct in take_profit_pcts:
                    for activation_threshold in activation_thresholds:
                        # Skip invalid combinations
                        # If both TP and SL are None, must use trailing stop
                        if stop_loss_pct is None and take_profit_pct is None:
                            # Must use trailing stop
                            use_trailing = True
                        else:
                            # Can use trailing stop or not
                            use_trailing = True  # Test with trailing stop
                        
                        params = base_entry.copy()
                        params.update({
                            'atr_length': atr_length,
                            'atr_mult': atr_mult,
                            'stop_loss_pct': stop_loss_pct,
                            'take_profit_pct': take_profit_pct,
                            'activation_threshold_pct': activation_threshold,
                            'use_trailing_stop': use_trailing,
                        })
                        
                        combinations.append(params)
    
    return combinations


def run_single_backtest(
    df: pd.DataFrame,
    params: dict,
    capital: float = 10000.0,
    leverage: float = 5.0,
    max_position_size: float = None,
    time_period: str = None
) -> dict:
    """Run a single backtest and return results."""
    try:
        # Use Bybit/Blofin fee structure:
        # - Maker: 0.01% (1 bps)
        # - Taker: 0.06% (6 bps) - default (assumes market orders)
        # - Funding: 0.01% per 8 hours (1 bps) - typical for positions < 24h
        engine = BacktestEngine(
            df,
            initial_capital=capital,
            leverage=leverage,
            max_position_size=max_position_size,
            time_period=time_period,
            taker_fee_bps=6.0,  # 0.06% taker fee (Bybit/Blofin)
            maker_fee_bps=1.0,  # 0.01% maker fee (Bybit/Blofin)
            funding_fee_bps_per_8h=1.0  # 0.01% per 8 hours funding fee
        )
        
        engine.run(quad_stoch_atr_trail_strategy, params, show_progress=False)
        
        # Calculate statistics
        result = {
            'params': params.copy(),
            'total_return': engine.capital - capital,
            'total_return_pct': ((engine.capital - capital) / capital) * 100,
            'total_trades': len(engine.trades),
            'winning_trades': sum(1 for t in engine.trades if t.pnl > 0),
            'losing_trades': sum(1 for t in engine.trades if t.pnl <= 0),
            'win_rate': 0.0,
            'liquidation_count': sum(1 for t in engine.trades if t.exit_reason == 'liquidation'),
            'stop_loss_count': sum(1 for t in engine.trades if t.exit_reason == 'stop_loss'),
            'take_profit_count': sum(1 for t in engine.trades if t.exit_reason == 'take_profit'),
            'trailing_stop_count': sum(1 for t in engine.trades if t.exit_reason == 'trailing_stop'),
        }
        
        if result['total_trades'] > 0:
            result['win_rate'] = result['winning_trades'] / result['total_trades']
            
            # Calculate average win/loss
            wins = [t.pnl for t in engine.trades if t.pnl > 0]
            losses = [t.pnl for t in engine.trades if t.pnl <= 0]
            
            result['avg_win'] = np.mean(wins) if wins else 0.0
            result['avg_loss'] = np.mean(losses) if losses else 0.0
            result['win_loss_ratio'] = abs(result['avg_win'] / result['avg_loss']) if result['avg_loss'] != 0 else 0.0
            
            # Calculate max drawdown
            equity_series = engine.equity_curve
            running_max = equity_series.expanding().max()
            drawdown = (equity_series - running_max) / running_max * 100
            result['max_drawdown'] = drawdown.min()
            
            # Calculate Sharpe ratio
            if len(equity_series) > 1:
                returns = equity_series.pct_change(fill_method=None).dropna()
                returns = returns[np.isfinite(returns)]
                if len(returns) > 0 and returns.std() > 0:
                    result['sharpe_ratio'] = (returns.mean() / returns.std()) * np.sqrt(252 * 24 * 60)
                else:
                    result['sharpe_ratio'] = 0.0
            else:
                result['sharpe_ratio'] = 0.0
        else:
            result['max_drawdown'] = 0.0
            result['sharpe_ratio'] = 0.0
            result['avg_win'] = 0.0
            result['avg_loss'] = 0.0
            result['win_loss_ratio'] = 0.0
        
        return result
        
    except Exception as e:
        return {
            'params': params.copy(),
            'error': str(e),
            'total_return': -999999,
            'total_trades': 0
        }


def main():
    parser = argparse.ArgumentParser(
        description="Comprehensive TP/SL/Trailing Stop parameter search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick test (100 combinations, 2-month data)
  python scripts/run_tp_sl_search.py --trials 100 --time-period 2m

  # Medium search (500 combinations, 2-month data)
  python scripts/run_tp_sl_search.py --trials 500 --time-period 2m

  # Overnight comprehensive search (all combinations, full data)
  python scripts/run_tp_sl_search.py --trials 0 --time-period full
        """
    )
    
    parser.add_argument(
        "--features",
        type=str,
        default="data/processed/JUPUSDT_1m_features.parquet",
        help="Path to features Parquet file"
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=0,
        help="Number of random combinations to test (0 = test all combinations)"
    )
    parser.add_argument(
        "--capital",
        type=float,
        default=10000.0,
        help="Initial capital"
    )
    parser.add_argument(
        "--leverage",
        type=float,
        default=5.0,
        help="Leverage multiplier (5.0 = 5x leverage)"
    )
    parser.add_argument(
        "--max-position",
        type=float,
        default=None,
        help="Maximum position size in USD (None = no limit)"
    )
    parser.add_argument(
        "--time-period",
        type=str,
        default="2m",
        choices=['1m', '2m', '3m', '6m', 'full'],
        help="Time period to test (1m, 2m, 3m, 6m, or full)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/tp_sl_search_results.json",
        help="Output file path for results"
    )
    parser.add_argument(
        "--sample",
        type=float,
        default=None,
        help="Sample fraction of combinations to test (0.1 = 10%%, for quick testing)"
    )
    
    args = parser.parse_args()
    
    features_path = Path(args.features)
    if not features_path.exists():
        print(f"Error: Features file not found: {features_path}")
        print("Please run test_features.py first to compute features.")
        return
    
    print("=" * 80)
    print("TP/SL/TRAILING STOP PARAMETER SEARCH")
    print("=" * 80)
    
    # Load features
    print(f"\nLoading features from {features_path}...")
    df = load_cached_features(features_path)
    print(f"✓ Loaded {len(df):,} rows, {len(df.columns)} columns")
    
    # Generate combinations
    print("\nGenerating parameter combinations...")
    all_combinations = generate_tp_sl_combinations()
    print(f"Total combinations: {len(all_combinations):,}")
    
    # Sample if requested
    if args.sample and args.sample < 1.0:
        sample_size = int(len(all_combinations) * args.sample)
        combinations = np.random.choice(all_combinations, size=sample_size, replace=False).tolist()
        print(f"Sampling {sample_size:,} combinations ({args.sample*100:.1f}%%)")
    elif args.trials > 0:
        # Random sample
        if args.trials < len(all_combinations):
            combinations = np.random.choice(all_combinations, size=args.trials, replace=False).tolist()
            print(f"Randomly sampling {args.trials:,} combinations")
        else:
            combinations = all_combinations
            print(f"Testing all {len(combinations):,} combinations")
    else:
        combinations = all_combinations
        print(f"Testing all {len(combinations):,} combinations")
    
    print(f"\nConfiguration:")
    print(f"  Capital: ${args.capital:,.2f}")
    print(f"  Leverage: {args.leverage}x")
    print(f"  Max position: ${args.max_position:,.2f}" if args.max_position else "  Max position: None")
    print(f"  Time period: {args.time_period}")
    print(f"  Combinations to test: {len(combinations):,}")
    
    # Estimate time
    estimated_time_per_trial = 0.5  # seconds (conservative estimate)
    total_estimated_seconds = len(combinations) * estimated_time_per_trial
    total_estimated_hours = total_estimated_seconds / 3600
    print(f"\nEstimated time: ~{total_estimated_hours:.1f} hours ({total_estimated_seconds/60:.0f} minutes)")
    
    # Run backtests
    print("\n" + "=" * 80)
    print("RUNNING BACKTESTS")
    print("=" * 80)
    
    results = []
    profitable_count = 0
    
    for i, params in enumerate(tqdm(combinations, desc="Testing combinations", unit="config")):
        result = run_single_backtest(
            df,
            params,
            capital=args.capital,
            leverage=args.leverage,
            max_position_size=args.max_position,
            time_period=args.time_period
        )
        
        results.append(result)
        
        if result.get('total_return_pct', 0) > 0:
            profitable_count += 1
        
        # Save intermediate results every 100 trials
        if (i + 1) % 100 == 0:
            intermediate_path = Path(args.output).parent / f"tp_sl_search_intermediate_{i+1}.json"
            with open(intermediate_path, 'w') as f:
                json.dump(results, f, indent=2)
    
    # Save final results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"\nSaving results to {output_path}...")
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Create summary
    results_df = pd.DataFrame(results)
    
    # Filter out errors
    valid_results = results_df[~results_df.get('error', pd.Series([False] * len(results_df))).notna()]
    
    if len(valid_results) > 0:
        profitable = valid_results[valid_results['total_return_pct'] > 0]
        
        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"Total combinations tested: {len(results):,}")
        print(f"Valid results: {len(valid_results):,}")
        print(f"Profitable configurations: {len(profitable):,} ({len(profitable)/len(valid_results)*100:.1f}%%)")
        
        if len(profitable) > 0:
            print(f"\nTop 10 Most Profitable Configurations:")
            print("-" * 80)
            top_profitable = profitable.nlargest(10, 'total_return_pct')
            
            for idx, row in top_profitable.iterrows():
                print(f"\n#{idx+1}: Return: {row['total_return_pct']:.2f}%%, "
                      f"Trades: {row['total_trades']}, "
                      f"Win Rate: {row['win_rate']*100:.1f}%%, "
                      f"Max DD: {row['max_drawdown']:.2f}%%")
                print(f"  SL: {row['params']['stop_loss_pct']}, "
                      f"TP: {row['params']['take_profit_pct']}, "
                      f"ATR: {row['params']['atr_length']}, "
                      f"ATR Mult: {row['params']['atr_mult']}")
        
        # Save CSV for easy analysis
        csv_path = output_path.with_suffix('.csv')
        valid_results.to_csv(csv_path, index=False)
        print(f"\n✓ Results saved to:")
        print(f"  JSON: {output_path}")
        print(f"  CSV: {csv_path}")
    
    print("\n" + "=" * 80)
    print("Search complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
