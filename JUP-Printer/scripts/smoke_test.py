"""
Smoke test: Load data, validate, and print stats.
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
from src.data.load_binance_zips import process_data


def main():
    parser = argparse.ArgumentParser(description="Smoke test: validate data loading")
    parser.add_argument(
        "--data_dir",
        type=str,
        required=True,
        help="Directory containing ZIP files (e.g., current directory: .)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/processed/JUPUSDT_1m.parquet",
        help="Output Parquet path"
    )
    parser.add_argument(
        "--symbol",
        type=str,
        default="JUPUSDT",
        help="Symbol prefix"
    )
    
    args = parser.parse_args()
    
    # Convert to Path and resolve
    data_dir = Path(args.data_dir).resolve()
    if not data_dir.exists():
        print(f"Error: Data directory does not exist: {data_dir}")
        return
    
    print(f"Smoke test: Loading data from {data_dir}")
    print("=" * 60)
    
    try:
        process_data(str(data_dir), args.output, args.symbol)
        print("\n" + "=" * 60)
        print("✓ Smoke test passed!")
    except Exception as e:
        print(f"\n✗ Smoke test failed: {e}")
        raise


if __name__ == "__main__":
    main()

