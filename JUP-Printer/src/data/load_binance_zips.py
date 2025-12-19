"""
Load Binance bulk format 1-minute candle ZIP files and convert to Parquet.

Binance CSV format (from ZIP):
open_time,open,high,low,close,volume,close_time,quote_volume,trades,buy_base_volume,buy_quote_volume,ignore
"""
import zipfile
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Optional
import argparse


def load_binance_zip(zip_path: Path) -> pd.DataFrame:
    """Load a single Binance ZIP file and return DataFrame."""
    with zipfile.ZipFile(zip_path, 'r') as zf:
        # Binance ZIPs typically contain one CSV file
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')]
        if not csv_files:
            raise ValueError(f"No CSV found in {zip_path}")
        
        # Read the first CSV
        # Binance bulk format may or may not have headers - try without header first
        with zf.open(csv_files[0]) as f:
            try:
                # Try reading without header (no header row)
                df = pd.read_csv(
                    f,
                    header=None,
                    names=[
                        'open_time', 'open', 'high', 'low', 'close', 'volume',
                        'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                        'buy_quote_volume', 'ignore'
                    ],
                    dtype={
                        'open_time': 'int64',
                        'open': 'float64',
                        'high': 'float64',
                        'low': 'float64',
                        'close': 'float64',
                        'volume': 'float64',
                        'close_time': 'int64',
                        'quote_volume': 'float64',
                        'trades': 'int64',
                        'buy_base_volume': 'float64',
                        'buy_quote_volume': 'float64',
                        'ignore': 'float64'
                    }
                )
            except (ValueError, TypeError) as e:
                # If that fails, the file likely has a header row - skip it
                f.seek(0)  # Reset to beginning
                df = pd.read_csv(
                    f,
                    header=0,  # Skip first row (header)
                    names=[
                        'open_time', 'open', 'high', 'low', 'close', 'volume',
                        'close_time', 'quote_volume', 'trades', 'buy_base_volume',
                        'buy_quote_volume', 'ignore'
                    ],
                    dtype={
                        'open_time': 'int64',
                        'open': 'float64',
                        'high': 'float64',
                        'low': 'float64',
                        'close': 'float64',
                        'volume': 'float64',
                        'close_time': 'int64',
                        'quote_volume': 'float64',
                        'trades': 'int64',
                        'buy_base_volume': 'float64',
                        'buy_quote_volume': 'float64',
                        'ignore': 'float64'
                    }
                )
    
    # Convert open_time from milliseconds to datetime
    df['datetime'] = pd.to_datetime(df['open_time'], unit='ms')
    df = df.set_index('datetime')
    
    # Drop ignore column if present
    if 'ignore' in df.columns:
        df = df.drop(columns=['ignore'])
    
    return df


def load_all_zips(data_dir: Path, symbol: str = "JUPUSDT") -> pd.DataFrame:
    """Load all ZIP files matching pattern and concatenate."""
    zip_files = sorted(data_dir.glob(f"{symbol}-1m-*.zip"))
    
    if not zip_files:
        raise ValueError(f"No ZIP files found in {data_dir} matching {symbol}-1m-*.zip")
    
    print(f"Found {len(zip_files)} ZIP files")
    
    dfs = []
    for zip_path in zip_files:
        print(f"Loading {zip_path.name}...")
        df = load_binance_zip(zip_path)
        dfs.append(df)
    
    # Concatenate all DataFrames
    combined = pd.concat(dfs, axis=0)
    
    # Sort by datetime
    combined = combined.sort_index()
    
    # Deduplicate (keep first occurrence)
    before_dedup = len(combined)
    combined = combined[~combined.index.duplicated(keep='first')]
    after_dedup = len(combined)
    
    if before_dedup != after_dedup:
        print(f"Removed {before_dedup - after_dedup} duplicate rows")
    
    return combined


def validate_continuity(df: pd.DataFrame, expected_interval_minutes: int = 1) -> dict:
    """Check for missing minutes in the dataset."""
    # Create expected index (every minute)
    start_time = df.index.min()
    end_time = df.index.max()
    expected_index = pd.date_range(
        start=start_time,
        end=end_time,
        freq=f'{expected_interval_minutes}min'
    )
    
    missing = expected_index.difference(df.index)
    gaps_count = len(missing)
    
    return {
        'gaps_count': gaps_count,
        'missing_times': missing[:10].tolist() if gaps_count > 0 else [],  # First 10
        'coverage_pct': (1 - gaps_count / len(expected_index)) * 100 if len(expected_index) > 0 else 0
    }


def process_data(data_dir: str, output_path: str, symbol: str = "JUPUSDT") -> None:
    """Main processing function."""
    data_dir = Path(data_dir)
    output_path = Path(output_path)
    
    # Create output directory if needed
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Loading data from {data_dir}")
    df = load_all_zips(data_dir, symbol)
    
    print(f"\nDataset stats:")
    print(f"  Rows: {len(df):,}")
    print(f"  Date range: {df.index.min()} to {df.index.max()}")
    print(f"  Columns: {list(df.columns)}")
    
    # Validate continuity
    validation = validate_continuity(df)
    print(f"\nContinuity check:")
    print(f"  Gaps: {validation['gaps_count']:,}")
    print(f"  Coverage: {validation['coverage_pct']:.2f}%")
    if validation['missing_times']:
        print(f"  First few missing times: {validation['missing_times'][:5]}")
    
    # Calculate basic stats
    df['returns'] = df['close'].pct_change()
    df['range_pct'] = ((df['high'] - df['low']) / df['close']) * 100
    
    print(f"\nPrice stats:")
    print(f"  Mean abs 1m return: {df['returns'].abs().mean():.6f}")
    print(f"  Avg range %: {df['range_pct'].mean():.4f}%")
    
    # Save to Parquet
    print(f"\nSaving to {output_path}...")
    df.to_parquet(output_path, compression='snappy', index=True)
    print(f"Saved {len(df):,} rows to {output_path}")
    
    # File size
    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"File size: {file_size_mb:.2f} MB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Binance ZIP files and convert to Parquet")
    parser.add_argument("--data_dir", type=str, required=True, help="Directory containing ZIP files")
    parser.add_argument("--output", type=str, default="data/processed/JUPUSDT_1m.parquet", help="Output Parquet path")
    parser.add_argument("--symbol", type=str, default="JUPUSDT", help="Symbol prefix (default: JUPUSDT)")
    
    args = parser.parse_args()
    process_data(args.data_dir, args.output, args.symbol)


