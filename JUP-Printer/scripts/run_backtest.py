"""
Enhanced CLI for running backtests with preset configurations.
Provides easy access to common backtest scenarios with time estimates.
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
from src.strategies.quad_stoch_scaling_trail import quad_stoch_scaling_trail_strategy
from src.strategies.quad_divergence_trail import quad_divergence_trail_strategy


# Strategy registry
STRATEGIES = {
    'basic': quad_stoch_atr_trail_strategy,
    'scaling': quad_stoch_scaling_trail_strategy,
    'divergence': quad_divergence_trail_strategy,
}

# Preset configurations
PRESETS = {
    'quick_test': {
        'description': 'Quick 2-month test with $1000 account, $200 max position',
        'time_period': '2m',
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage': 1.0,
        'trials': 50,
        'sample': 0.1,
        'estimated_time': '2-5 minutes'
    },
    'standard_test': {
        'description': 'Standard 2-month test with $1000 account, $200 max position, 5x leverage',
        'time_period': '2m',
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage': 5.0,
        'trials': 100,
        'sample': None,
        'estimated_time': '5-10 minutes'
    },
    'scaling_test': {
        'description': 'Scaling strategy test - 2 months, $1000 account, $200 max position',
        'time_period': '2m',
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage': 5.0,
        'strategy': 'scaling',
        'trials': 200,
        'sample': None,
        'estimated_time': '10-20 minutes'
    },
    'leverage_scan': {
        'description': 'Test different leverage levels (5x-10x) on 2-month data',
        'time_period': '2m',
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage_range': [5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        'trials': 50,
        'sample': None,
        'estimated_time': '15-30 minutes'
    },
    'full_validation': {
        'description': 'Full 11-month validation run - use sparingly',
        'time_period': 'full',
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage': 5.0,
        'trials': 500,
        'sample': None,
        'estimated_time': '2-4 hours'
    },
    'monthly_comparison': {
        'description': 'Compare performance across different time periods',
        'time_periods': ['1m', '2m', '3m', '6m'],
        'capital': 1000.0,
        'max_position_size': 200.0,
        'leverage': 5.0,
        'trials': 100,
        'sample': None,
        'estimated_time': '20-40 minutes'
    }
}


def print_presets():
    """Print available preset configurations."""
    print("\nAvailable Preset Configurations:")
    print("=" * 70)
    for preset_name, preset_config in PRESETS.items():
        print(f"\n{preset_name.upper()}")
        print(f"  {preset_config['description']}")
        print(f"  Estimated Time: {preset_config.get('estimated_time', 'Unknown')}")
        if 'time_period' in preset_config:
            print(f"  Time Period: {preset_config['time_period']}")
        if 'leverage' in preset_config:
            print(f"  Leverage: {preset_config['leverage']}x")
        if 'leverage_range' in preset_config:
            print(f"  Leverage Range: {preset_config['leverage_range']}")
        print(f"  Trials: {preset_config['trials']}")
        if preset_config.get('sample'):
            print(f"  Sample: {preset_config['sample']*100}%")
    print("\n" + "=" * 70)


def run_single_backtest(
    data_path: Path,
    features_path: Path,
    strategy_func,
    strategy_params: dict,
    time_period: str = None,
    capital: float = 1000.0,
    max_position_size: float = 200.0,
    leverage: float = 1.0,
    fee_bps: float = 4.0
) -> dict:
    """Run a single backtest and return results."""
    # Load features
    if not features_path.exists():
        print(f"Features not found. Computing features...")
        df_data = pd.read_parquet(data_path)
        df = compute_and_cache_features(df_data, features_path)
    else:
        df = load_cached_features(features_path)
    
    # Initialize engine
    engine = BacktestEngine(
        data=df,
        initial_capital=capital,
        fee_bps=fee_bps,
        leverage=leverage,
        max_position_size=max_position_size,
        time_period=time_period
    )
    
    # Run backtest
    result = engine.run(strategy_func, strategy_params, show_progress=False)
    
    return {
        'total_return': result.total_return,
        'max_drawdown': result.max_drawdown,
        'total_trades': result.total_trades,
        'win_rate': result.win_rate,
        'sharpe_ratio': result.sharpe_ratio,
        'winning_trades': result.winning_trades,
        'losing_trades': result.losing_trades,
        'final_capital': engine.capital
    }


def main():
    parser = argparse.ArgumentParser(
        description="Enhanced backtest runner with preset configurations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available presets
  python scripts/run_backtest.py --list-presets

  # Run a quick test preset
  python scripts/run_backtest.py --preset quick_test

  # Run custom backtest
  python scripts/run_backtest.py --time-period 2m --capital 1000 --max-position 200 --leverage 5

  # Test scaling strategy
  python scripts/run_backtest.py --strategy scaling --time-period 2m --capital 1000 --max-position 200
        """
    )
    
    parser.add_argument('--list-presets', action='store_true', help='List available preset configurations')
    parser.add_argument('--preset', type=str, help='Use a preset configuration')
    parser.add_argument('--data', type=str, default='data/processed/JUPUSDT_1m.parquet', help='Data file path')
    parser.add_argument('--features', type=str, default='data/processed/JUPUSDT_1m_features.parquet', help='Features file path')
    parser.add_argument('--strategy', type=str, choices=['basic', 'scaling', 'divergence'], default='basic', help='Strategy type')
    parser.add_argument('--time-period', type=str, choices=['1m', '2m', '3m', '6m', 'full'], help='Time period to test')
    parser.add_argument('--capital', type=float, default=1000.0, help='Initial capital in USD')
    parser.add_argument('--max-position', type=float, default=200.0, help='Maximum position size in USD')
    parser.add_argument('--leverage', type=float, default=1.0, help='Leverage multiplier (e.g., 5.0 for 5x)')
    parser.add_argument('--fee-bps', type=float, default=4.0, help='Trading fee in basis points')
    parser.add_argument('--initial-position-size', type=float, help='Initial position size in USD (for scaling strategy)')
    
    # Strategy parameters
    parser.add_argument('--stoch-k1', type=int, default=9, help='Stochastic K1 length')
    parser.add_argument('--stoch-k2', type=int, default=50, help='Stochastic K2 length')
    parser.add_argument('--stoch-k3', type=int, default=250, help='Stochastic K3 length')
    parser.add_argument('--stoch-k4', type=int, default=750, help='Stochastic K4 length')
    parser.add_argument('--oversold', type=float, default=5.0, help='Oversold threshold')
    parser.add_argument('--overbought', type=float, default=95.0, help='Overbought threshold')
    parser.add_argument('--atr-length', type=int, default=14, help='ATR length')
    parser.add_argument('--atr-mult', type=float, default=3.0, help='ATR multiplier')
    
    args = parser.parse_args()
    
    # List presets if requested
    if args.list_presets:
        print_presets()
        return
    
    # Load preset if specified
    preset_config = None
    if args.preset:
        if args.preset not in PRESETS:
            print(f"Error: Unknown preset '{args.preset}'")
            print("Use --list-presets to see available presets")
            return
        preset_config = PRESETS[args.preset]
        print(f"\nUsing preset: {args.preset}")
        print(f"Description: {preset_config['description']}")
        print(f"Estimated Time: {preset_config.get('estimated_time', 'Unknown')}\n")
    
    # Determine configuration
    time_period = args.time_period or (preset_config.get('time_period') if preset_config else None)
    capital = args.capital if args.capital != 1000.0 else (preset_config.get('capital', 1000.0) if preset_config else 1000.0)
    max_position_size = args.max_position if args.max_position != 200.0 else (preset_config.get('max_position_size', 200.0) if preset_config else 200.0)
    leverage = args.leverage if args.leverage != 1.0 else (preset_config.get('leverage', 1.0) if preset_config else 1.0)
    strategy_type = args.strategy if args.strategy != 'basic' else (preset_config.get('strategy', 'basic') if preset_config else 'basic')
    
    # Validate files
    data_path = Path(args.data)
    features_path = Path(args.features)
    
    if not data_path.exists():
        print(f"Error: Data file not found: {data_path}")
        print("Please run: python scripts/smoke_test.py --data_dir .")
        return
    
    # Build strategy parameters
    strategy_params = {
        'stoch_k1': args.stoch_k1,
        'stoch_k2': args.stoch_k2,
        'stoch_k3': args.stoch_k3,
        'stoch_k4': args.stoch_k4,
        'oversold': args.oversold,
        'overbought': args.overbought,
        'atr_length': args.atr_length,
        'atr_mult': args.atr_mult,
    }
    
    # Add strategy-specific parameters
    if strategy_type == 'scaling':
        strategy_params.update({
            'scale_levels': [0.02, 0.04, 0.06, 0.08, 0.10],  # 2%, 4%, 6%, 8%, 10%
            'max_scales': 5,
            'scale_multiplier': 1.5,  # 50% increase per scale
            'initial_position_size_usd': args.initial_position_size
        })
    elif strategy_type == 'divergence':
        strategy_params['divergence_lookback'] = 20
    
    strategy_func = STRATEGIES[strategy_type]
    
    # Print configuration
    print("\n" + "=" * 70)
    print("BACKTEST CONFIGURATION")
    print("=" * 70)
    print(f"Strategy: {strategy_type}")
    print(f"Time Period: {time_period or 'Full dataset'}")
    print(f"Initial Capital: ${capital:,.2f}")
    print(f"Max Position Size: ${max_position_size:,.2f}")
    print(f"Leverage: {leverage}x")
    print(f"Fee: {args.fee_bps} bps")
    print("\nStrategy Parameters:")
    for key, value in strategy_params.items():
        print(f"  {key}: {value}")
    print("=" * 70 + "\n")
    
    # Run backtest
    try:
        result = run_single_backtest(
            data_path=data_path,
            features_path=features_path,
            strategy_func=strategy_func,
            strategy_params=strategy_params,
            time_period=time_period,
            capital=capital,
            max_position_size=max_position_size,
            leverage=leverage,
            fee_bps=args.fee_bps
        )
        
        # Print results
        print("\n" + "=" * 70)
        print("BACKTEST RESULTS")
        print("=" * 70)
        print(f"Total Return: {result['total_return']:.2f}%")
        print(f"Final Capital: ${result['final_capital']:,.2f}")
        print(f"Max Drawdown: {result['max_drawdown']:.2f}%")
        print(f"Total Trades: {result['total_trades']}")
        print(f"Winning Trades: {result['winning_trades']}")
        print(f"Losing Trades: {result['losing_trades']}")
        print(f"Win Rate: {result['win_rate']:.2%}")
        print(f"Sharpe Ratio: {result['sharpe_ratio']:.2f}")
        print("=" * 70)
        
    except Exception as e:
        print(f"\nError during backtest: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
