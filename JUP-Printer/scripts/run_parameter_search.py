"""
User-friendly wrapper for multi-strategy parameter search.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
from src.search.random_search import run_multi_strategy_search, STRATEGIES


def parse_strategy_distribution(dist_str: str, total_trials: int) -> dict:
    """
    Parse strategy distribution string.
    
    Format: "basic:200,scaling:150,divergence:150" or "equal" for equal distribution
    """
    if dist_str.lower() == 'equal':
        return None  # Will trigger equal distribution
    
    distribution = {}
    parts = dist_str.split(',')
    total = 0
    
    for part in parts:
        if ':' not in part:
            raise ValueError(f"Invalid format in '{part}'. Use 'strategy:count' format.")
        
        strategy_type, count_str = part.split(':', 1)
        strategy_type = strategy_type.strip()
        count = int(count_str.strip())
        
        if strategy_type not in STRATEGIES:
            raise ValueError(f"Unknown strategy type: {strategy_type}. Available: {list(STRATEGIES.keys())}")
        
        distribution[strategy_type] = count
        total += count
    
    if total != total_trials:
        print(f"Warning: Distribution sums to {total}, but total_trials is {total_trials}")
        print(f"Adjusting distribution proportionally...")
        scale = total_trials / total
        distribution = {k: int(v * scale) for k, v in distribution.items()}
    
    return distribution


def main():
    parser = argparse.ArgumentParser(
        description="Multi-strategy parameter search for finding profitable configurations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Equal distribution across all strategies (500 trials = ~166 each)
  python scripts/run_parameter_search.py --trials 500

  # Custom distribution
  python scripts/run_parameter_search.py --trials 500 --distribution "basic:200,scaling:150,divergence:150"

  # Test only basic strategy
  python scripts/run_parameter_search.py --trials 100 --distribution "basic:100"

  # Test only scaling and divergence
  python scripts/run_parameter_search.py --trials 300 --distribution "scaling:150,divergence:150"
        """
    )
    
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
        "--trials",
        type=int,
        default=500,
        help="Total number of trials to run"
    )
    parser.add_argument(
        "--distribution",
        type=str,
        default="equal",
        help='Strategy distribution. Format: "basic:200,scaling:150,divergence:150" or "equal" for equal distribution'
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
    parser.add_argument(
        "--output",
        type=str,
        default="results/random_search_results.json",
        help="Output JSON path"
    )
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="Don't export CSV file"
    )
    parser.add_argument(
        "--sample",
        type=float,
        default=None,
        help="Sample ratio (0.0-1.0) to use subset of data for faster testing. "
             "e.g., 0.1 = 10%% of data. Use for quick testing, full data for final validation."
    )
    parser.add_argument(
        "--leverage",
        type=float,
        default=None,
        help="Leverage multiplier (e.g., 5.0 for 5x). If not specified, will be randomized per trial."
    )
    parser.add_argument(
        "--max-position",
        type=float,
        default=None,
        help="Maximum position size in USD (e.g., 200.0). If not specified, will be randomized per trial."
    )
    parser.add_argument(
        "--time-period",
        type=str,
        choices=['1m', '2m', '3m', '6m', 'full'],
        default=None,
        help="Time period to test (1m=1 month, 2m=2 months, etc.). If not specified, uses full dataset."
    )
    
    args = parser.parse_args()
    
    # Validate data files exist
    data_path = Path(args.data)
    features_path = Path(args.features)
    
    if not data_path.exists():
        print(f"Error: Data file not found: {data_path}")
        print("Please run smoke_test.py first to process the ZIP files.")
        return
    
    if not features_path.exists():
        print(f"Error: Features file not found: {features_path}")
        print("Please run test_features.py first to compute features.")
        return
    
    # Parse strategy distribution
    try:
        strategy_distribution = parse_strategy_distribution(args.distribution, args.trials)
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    # Show available strategies
    print("Available strategies:")
    for strategy_type, info in STRATEGIES.items():
        print(f"  {strategy_type}: {info['display_name']}")
    
    print(f"\nStarting parameter search...")
    print(f"  Total trials: {args.trials}")
    print(f"  Initial capital: ${args.capital:,.2f}")
    print(f"  Fee: {args.fee_bps} bps")
    
    # Run search
    try:
        # Validate sample ratio
        sample_ratio = args.sample
        if sample_ratio is not None:
            if not 0 < sample_ratio <= 1.0:
                print(f"Error: Sample ratio must be between 0 and 1, got {sample_ratio}")
                return
            print(f"  Using {sample_ratio*100:.1f}% sample of data for faster testing")
        
        results, summary = run_multi_strategy_search(
            data_path=str(data_path),
            features_path=str(features_path),
            n_trials=args.trials,
            strategy_distribution=strategy_distribution,
            initial_capital=args.capital,
            fee_bps=args.fee_bps,
            output_path=args.output,
            export_csv=not args.no_csv,
            sample_ratio=sample_ratio,
            leverage=args.leverage,
            max_position_size=args.max_position,
            time_period=args.time_period
        )
        
        print(f"\n{'=' * 60}")
        print("Search completed successfully!")
        print(f"{'=' * 60}")
        
    except Exception as e:
        print(f"\nError during search: {e}")
        import traceback
        traceback.print_exc()
        return


if __name__ == "__main__":
    main()

