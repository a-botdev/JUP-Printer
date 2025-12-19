"""
Random search for parameter optimization with multi-strategy support.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import random
import pandas as pd
import json
import csv
from typing import Dict, List, Any, Optional, Tuple
from src.backtest.engine import BacktestEngine
from src.features.cache import load_cached_features
from src.strategies.quad_stoch_atr_trail import quad_stoch_atr_trail_strategy
from src.strategies.quad_stoch_scaling_trail import quad_stoch_scaling_trail_strategy
from src.strategies.quad_divergence_trail import quad_divergence_trail_strategy


# Strategy registry
STRATEGIES = {
    'basic': {
        'name': 'quad_stoch_atr_trail',
        'func': quad_stoch_atr_trail_strategy,
        'display_name': 'Quad-Stoch + ATR Trailing'
    },
    'scaling': {
        'name': 'quad_stoch_scaling_trail',
        'func': quad_stoch_scaling_trail_strategy,
        'display_name': 'Quad-Stoch + Scaling Ladder'
    },
    'divergence': {
        'name': 'quad_divergence_trail',
        'func': quad_divergence_trail_strategy,
        'display_name': 'Quad-Stoch + Divergence'
    }
}


def generate_base_params(
    leverage: Optional[float] = None,
    max_position_size: Optional[float] = None
) -> Dict[str, Any]:
    """Generate base parameters common to all strategies."""
    params = {
        'stoch_k1': random.randint(5, 14),
        'stoch_k2': random.randint(30, 90),
        'stoch_k3': random.randint(150, 450),
        'stoch_k4': random.randint(500, 1200),
        'oversold': random.uniform(2.0, 12.0),
        'overbought': random.uniform(88.0, 99.0),
        'atr_length': random.randint(2, 14),
        'atr_mult': random.uniform(2.0, 10.0),
        'activation_threshold_pct': random.choice([None, random.uniform(0.2, 2.0)])
    }
    
    # Add leverage and position sizing if provided
    if leverage is not None:
        params['leverage'] = leverage
    else:
        params['leverage'] = random.choice([1.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    
    if max_position_size is not None:
        params['max_position_size'] = max_position_size
    else:
        # Randomize between 100-300 USD
        params['max_position_size'] = random.uniform(100.0, 300.0)
    
    return params


def generate_params_for_strategy(
    strategy_type: str,
    leverage: Optional[float] = None,
    max_position_size: Optional[float] = None
) -> Dict[str, Any]:
    """
    Generate strategy-specific parameters.
    
    Args:
        strategy_type: 'basic', 'scaling', or 'divergence'
        leverage: Leverage multiplier (if None, randomized)
        max_position_size: Max position size in USD (if None, randomized)
    
    Returns:
        Dictionary of parameters for the strategy
    """
    params = generate_base_params(leverage=leverage, max_position_size=max_position_size)
    
    if strategy_type == 'basic':
        # Basic strategy - no additional params needed
        pass
    
    elif strategy_type == 'scaling':
        # Scaling strategy - add scaling ladder parameters
        num_levels = random.randint(3, 5)
        max_scales = num_levels
        
        # Generate monotonic scale levels (1-3%, 2-6%, ... up to 8-14%)
        scale_levels = []
        base_pct = random.uniform(0.01, 0.03)  # 1-3%
        increment = random.uniform(0.01, 0.03)  # 1-3% increments
        
        for i in range(num_levels):
            level = base_pct + (i * increment)
            scale_levels.append(round(level, 4))
        
        # Generate scale limit offsets (0.05% to 0.40%)
        scale_limit_offsets = [
            random.uniform(0.05, 0.40) for _ in range(num_levels)
        ]
        
        params['scale_levels'] = scale_levels
        params['max_scales'] = max_scales
        params['scale_limit_offsets'] = scale_limit_offsets
        params['initial_limit_offset'] = random.uniform(0.01, 0.10)
        params['scale_multiplier'] = random.uniform(1.3, 1.7)  # 30-70% increase per scale
        params['initial_position_size_usd'] = random.uniform(50.0, 200.0)  # Initial position size
    
    elif strategy_type == 'divergence':
        # Divergence strategy - add divergence lookback
        params['divergence_lookback'] = random.randint(10, 50)
    
    else:
        raise ValueError(f"Unknown strategy type: {strategy_type}")
    
    return params


def filter_profitable(results: List[Dict[str, Any]], min_return: float = 0.0) -> List[Dict[str, Any]]:
    """Filter results to only include profitable strategies."""
    return [r for r in results if r['total_return'] >= min_return]


def analyze_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyze results and generate summary statistics.
    
    Returns:
        Dictionary with summary statistics
    """
    if not results:
        return {}
    
    # Group by strategy type
    by_strategy = {}
    for result in results:
        strategy_type = result.get('strategy_type', 'unknown')
        if strategy_type not in by_strategy:
            by_strategy[strategy_type] = []
        by_strategy[strategy_type].append(result)
    
    # Calculate statistics
    summary = {
        'total_trials': len(results),
        'profitable_count': len([r for r in results if r['total_return'] > 0]),
        'profitable_rate': len([r for r in results if r['total_return'] > 0]) / len(results) * 100,
        'by_strategy': {}
    }
    
    # Per-strategy statistics
    for strategy_type, strategy_results in by_strategy.items():
        if not strategy_results:
            continue
        
        returns = [r['total_return'] for r in strategy_results]
        sharpe_ratios = [r['sharpe_ratio'] for r in strategy_results if not pd.isna(r['sharpe_ratio'])]
        win_rates = [r['win_rate'] for r in strategy_results if r['total_trades'] > 0]
        
        summary['by_strategy'][strategy_type] = {
            'count': len(strategy_results),
            'profitable_count': len([r for r in strategy_results if r['total_return'] > 0]),
            'profitable_rate': len([r for r in strategy_results if r['total_return'] > 0]) / len(strategy_results) * 100,
            'avg_return': sum(returns) / len(returns) if returns else 0,
            'max_return': max(returns) if returns else 0,
            'min_return': min(returns) if returns else 0,
            'avg_sharpe': sum(sharpe_ratios) / len(sharpe_ratios) if sharpe_ratios else 0,
            'avg_win_rate': sum(win_rates) / len(win_rates) if win_rates else 0,
            'best_config': max(strategy_results, key=lambda x: x['total_return']) if strategy_results else None
        }
    
    return summary


def run_multi_strategy_search(
    data_path: str,
    features_path: str,
    n_trials: int = 500,
    strategy_distribution: Optional[Dict[str, int]] = None,
    initial_capital: float = 10000.0,
    fee_bps: float = 4.0,
    output_path: str = "results/random_search_results.json",
    export_csv: bool = True,
    sample_ratio: Optional[float] = None,
    leverage: Optional[float] = None,
    max_position_size: Optional[float] = None,
    time_period: Optional[str] = None
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Run random search over parameter space for multiple strategy types.
    
    Args:
        data_path: Path to processed data
        features_path: Path to cached features
        n_trials: Total number of trials
        strategy_distribution: Dict mapping strategy types to trial counts.
                              If None, distributes equally across all strategies.
        initial_capital: Starting capital
        fee_bps: Trading fee in basis points
        output_path: Output JSON path
        export_csv: Whether to export CSV version
        sample_ratio: Sample ratio (0.0-1.0) to use subset of data for faster testing.
                     If None, uses full dataset. Samples by taking every Nth row.
        leverage: Leverage multiplier (if None, will be randomized per trial)
        max_position_size: Maximum position size in USD (if None, will be randomized per trial)
        time_period: Time period filter ('1m', '2m', '3m', '6m', 'full' or None)
    
    Returns:
        Tuple of (results list, summary statistics dict)
    """
    # Load data
    print(f"Loading features from {features_path}...")
    df = load_cached_features(Path(features_path))
    print(f"Loaded {len(df):,} rows")
    
    # Apply sampling if requested
    if sample_ratio is not None and 0 < sample_ratio < 1.0:
        original_len = len(df)
        # Sample by taking every Nth row to preserve time structure
        step = int(1.0 / sample_ratio)
        df = df.iloc[::step].copy()
        print(f"Sampling: Using {len(df):,} rows ({sample_ratio*100:.1f}% of data, every {step} rows)")
        print(f"  Date range: {df.index.min()} to {df.index.max()}")
    
    # Determine strategy distribution
    if strategy_distribution is None:
        # Equal distribution across all strategies
        trials_per_strategy = n_trials // len(STRATEGIES)
        remainder = n_trials % len(STRATEGIES)
        strategy_distribution = {}
        for i, strategy_type in enumerate(STRATEGIES.keys()):
            strategy_distribution[strategy_type] = trials_per_strategy + (1 if i < remainder else 0)
    else:
        # Validate distribution sums to n_trials
        total = sum(strategy_distribution.values())
        if total != n_trials:
            print(f"Warning: Strategy distribution sums to {total}, adjusting to {n_trials}")
            scale = n_trials / total
            strategy_distribution = {k: int(v * scale) for k, v in strategy_distribution.items()}
    
    print(f"\nStrategy distribution:")
    for strategy_type, count in strategy_distribution.items():
        display_name = STRATEGIES[strategy_type]['display_name']
        print(f"  {display_name}: {count} trials")
    
    results = []
    trial_num = 0
    
    print(f"\nRunning {n_trials} total trials...")
    print("=" * 60)
    
    # Try to import tqdm for progress bars
    try:
        from tqdm import tqdm
        use_tqdm = True
    except ImportError:
        use_tqdm = False
        print("Note: Install tqdm for progress bars: pip install tqdm")
    
    # Run trials for each strategy type
    for strategy_type, trial_count in strategy_distribution.items():
        if trial_count == 0:
            continue
        
        strategy_info = STRATEGIES[strategy_type]
        strategy_func = strategy_info['func']
        display_name = strategy_info['display_name']
        
        print(f"\nTesting {display_name} ({trial_count} trials)...")
        
        # Create progress bar for this strategy
        if use_tqdm:
            pbar = tqdm(total=trial_count, desc=f"  {display_name[:30]}", unit="trial")
        else:
            pbar = None
        
        for _ in range(trial_count):
            trial_num += 1
            params = generate_params_for_strategy(strategy_type)
            
            # Extract engine parameters
            engine_leverage = params.pop('leverage', leverage if leverage is not None else 1.0)
            engine_max_position = params.pop('max_position_size', max_position_size)
            engine_time_period = params.pop('time_period', time_period)
            
            # Initialize engine with new features
            engine = BacktestEngine(
                data=df,
                initial_capital=initial_capital,
                fee_bps=fee_bps,
                leverage=engine_leverage,
                max_position_size=engine_max_position,
                time_period=engine_time_period
            )
            
            # Run backtest
            try:
                result = engine.run(strategy_func, params, show_progress=False)
                
                # Store results
                trial_result = {
                    'trial': trial_num,
                    'strategy_type': strategy_type,
                    'strategy_name': display_name,
                    'params': params,
                    'total_return': result.total_return,
                    'max_drawdown': result.max_drawdown,
                    'total_trades': result.total_trades,
                    'win_rate': result.win_rate,
                    'sharpe_ratio': result.sharpe_ratio,
                    'winning_trades': result.winning_trades,
                    'losing_trades': result.losing_trades
                }
                
                results.append(trial_result)
                
                # Update progress bar
                if pbar:
                    pbar.set_postfix({
                        'Return': f"{result.total_return:.1f}%",
                        'Trades': result.total_trades,
                        'Best': f"{max([r['total_return'] for r in results], default=0):.1f}%"
                    })
                    pbar.update(1)
                elif trial_num % 50 == 0 or trial_num == 1:
                    print(f"  Trial {trial_num}/{n_trials}: "
                          f"Return={result.total_return:.2f}%, "
                          f"Trades={result.total_trades}, "
                          f"WinRate={result.win_rate:.2%}, "
                          f"Strategy={strategy_type}")
            
            except Exception as e:
                if pbar:
                    pbar.update(1)
                print(f"  Trial {trial_num} failed: {e}")
                continue
        
        if pbar:
            pbar.close()
    
    # Sort by total return
    results.sort(key=lambda x: x['total_return'], reverse=True)
    
    # Generate summary statistics
    summary = analyze_results(results)
    
    # Save results
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save JSON with summary
    output_data = {
        'summary': summary,
        'results': results
    }
    
    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2, default=str)
    
    print(f"\n{'=' * 60}")
    print(f"Search complete! Results saved to {output_path}")
    
    # Print summary (handle empty results)
    if not results:
        print(f"\n{'=' * 60}")
        print("WARNING: No successful trials!")
        print("=" * 60)
        print("All trials failed. Check the error messages above.")
        print("Common issues:")
        print("  - Missing indicator columns in features file")
        print("  - Strategy code errors")
        print("  - Data format issues")
        return results, {}
    
    # Print summary
    print(f"\n{'=' * 60}")
    print("SUMMARY STATISTICS")
    print("=" * 60)
    
    if summary and 'total_trials' in summary:
        print(f"Total Trials: {summary['total_trials']}")
        print(f"Profitable Configs: {summary.get('profitable_count', 0)} ({summary.get('profitable_rate', 0):.1f}%)")
        
        # Per-strategy summary
        if 'by_strategy' in summary and summary['by_strategy']:
            print(f"\nPer-Strategy Statistics:")
            for strategy_type, stats in summary['by_strategy'].items():
                display_name = STRATEGIES[strategy_type]['display_name']
                print(f"\n  {display_name}:")
                print(f"    Trials: {stats.get('count', 0)}")
                print(f"    Profitable: {stats.get('profitable_count', 0)} ({stats.get('profitable_rate', 0):.1f}%)")
                print(f"    Avg Return: {stats.get('avg_return', 0):.2f}%")
                print(f"    Best Return: {stats.get('max_return', 0):.2f}%")
                print(f"    Avg Sharpe: {stats.get('avg_sharpe', 0):.2f}")
                print(f"    Avg Win Rate: {stats.get('avg_win_rate', 0):.2%}")
    
    # Top performers
    if results:
        print(f"\n{'=' * 60}")
        print("TOP 10 PERFORMERS")
        print("=" * 60)
        for i, res in enumerate(results[:10], 1):
            print(f"\n{i}. {res['strategy_name']} | "
                  f"Return: {res['total_return']:.2f}% | "
                  f"Max DD: {res['max_drawdown']:.2f}% | "
                  f"Trades: {res['total_trades']} | "
                  f"Win Rate: {res['win_rate']:.2%} | "
                  f"Sharpe: {res['sharpe_ratio']:.2f}")
            print(f"   Params: stoch_k1={res['params']['stoch_k1']}, "
                  f"stoch_k2={res['params']['stoch_k2']}, "
                  f"OS={res['params']['oversold']:.1f}, "
                  f"OB={res['params']['overbought']:.1f}, "
                  f"ATR_len={res['params']['atr_length']}, "
                  f"ATR_mult={res['params']['atr_mult']:.1f}")
        
        # Best per strategy
        if summary and 'by_strategy' in summary:
            print(f"\n{'=' * 60}")
            print("BEST CONFIG PER STRATEGY")
            print("=" * 60)
            for strategy_type, stats in summary['by_strategy'].items():
                if stats.get('best_config'):
                    best = stats['best_config']
                    print(f"\n{STRATEGIES[strategy_type]['display_name']}:")
                    print(f"  Return: {best['total_return']:.2f}% | "
                          f"Max DD: {best['max_drawdown']:.2f}% | "
                          f"Trades: {best['total_trades']} | "
                          f"Win Rate: {best['win_rate']:.2%}")
    
    # Export CSV if requested
    if export_csv:
        csv_path = output_path.with_suffix('.csv')
        export_results_to_csv(results, csv_path)
        print(f"\nCSV export saved to {csv_path}")
    
    # Save profitable configs separately
    profitable = filter_profitable(results, min_return=0.0)
    if profitable:
        profitable_path = output_path.parent / f"{output_path.stem}_profitable.json"
        with open(profitable_path, 'w') as f:
            json.dump(profitable, f, indent=2, default=str)
        print(f"Profitable configs ({len(profitable)}) saved to {profitable_path}")
    
    return results, summary


def export_results_to_csv(results: List[Dict[str, Any]], csv_path: Path) -> None:
    """Export results to CSV format for easier analysis."""
    if not results:
        return
    
    # Flatten params for CSV
    rows = []
    for result in results:
        row = {
            'trial': result['trial'],
            'strategy_type': result['strategy_type'],
            'strategy_name': result['strategy_name'],
            'total_return': result['total_return'],
            'max_drawdown': result['max_drawdown'],
            'total_trades': result['total_trades'],
            'win_rate': result['win_rate'],
            'sharpe_ratio': result['sharpe_ratio'],
            'winning_trades': result['winning_trades'],
            'losing_trades': result['losing_trades'],
        }
        
        # Add all params as columns
        params = result['params']
        for key, value in params.items():
            if isinstance(value, list):
                row[f'param_{key}'] = str(value)  # Convert list to string
            else:
                row[f'param_{key}'] = value
        
        rows.append(row)
    
    df = pd.DataFrame(rows)
    df.to_csv(csv_path, index=False)


# Backward compatibility
def run_random_search(
    data_path: str,
    features_path: str,
    n_trials: int = 100,
    initial_capital: float = 10000.0,
    fee_bps: float = 4.0,
    output_path: str = "results/random_search_results.json"
) -> List[Dict[str, Any]]:
    """
    Legacy function for backward compatibility.
    Runs basic strategy only.
    """
    results, _ = run_multi_strategy_search(
        data_path=data_path,
        features_path=features_path,
        n_trials=n_trials,
        strategy_distribution={'basic': n_trials},
        initial_capital=initial_capital,
        fee_bps=fee_bps,
        output_path=output_path,
        export_csv=False
    )
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Random search for parameter optimization")
    parser.add_argument("--data", type=str, default="data/processed/JUPUSDT_1m.parquet")
    parser.add_argument("--features", type=str, default="data/processed/JUPUSDT_1m_features.parquet")
    parser.add_argument("--trials", type=int, default=100, help="Number of random trials")
    parser.add_argument("--capital", type=float, default=10000.0)
    parser.add_argument("--fee_bps", type=float, default=4.0)
    parser.add_argument("--output", type=str, default="results/random_search_results.json")
    
    args = parser.parse_args()
    
    run_random_search(
        args.data,
        args.features,
        args.trials,
        args.capital,
        args.fee_bps,
        args.output
    )

