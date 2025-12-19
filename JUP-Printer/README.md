# JUP-Printer: High-Performance Backtesting System

A fast backtesting system for JUPUSDT perpetual strategies derived from Pine Script indicators (quad-stochastic extremes, divergence variants, scaling ladders, ATR trailing exits, etc.).

**🚀 Quick Start:** See [QUICK_START.md](QUICK_START.md) for common command examples and workflows.

## Features

- **Fast Data Ingestion**: Load and process Binance bulk format 1-minute candle ZIP files
- **Feature Caching**: Precompute indicators once and reuse across millions of strategy configs
- **Flexible Backtest Engine**: Support for long/short, market/limit orders, fees, trailing stops
- **Multiple Strategy Types**: Quad-stoch, scaling ladders, divergence confirmation
- **Parameter Search**: Random search baseline (successive halving and Optuna coming soon)
- **Time Period Filtering**: Test on 1m, 2m, 3m, 6m, or full dataset
- **Leverage Support**: Test strategies with 1x-10x leverage
- **Position Sizing**: Max position size constraints and scaling strategies
- **Enhanced CLI**: Preset configurations and easy-to-use command interface

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Data Ingestion (Smoke Test)

Load all ZIP files from your data directory and convert to Parquet:

```bash
python scripts/smoke_test.py --data_dir .
```

This will:
- Load all `JUPUSDT-1m-*.zip` files from the specified directory
- Concatenate, sort, and deduplicate the data
- Validate continuity (check for missing minutes)
- Save to `data/processed/JUPUSDT_1m.parquet`
- Print dataset statistics (row count, date range, gaps, mean returns, etc.)

**Example output:**
```
Found 11 ZIP files
Loading JUPUSDT-1m-2025-01.zip...
...
Dataset stats:
  Rows: 475,200
  Date range: 2025-01-01 00:00:00 to 2025-11-30 23:59:00
  Gaps: 1,234
  Coverage: 99.74%
  Mean abs 1m return: 0.001234
  Avg range %: 0.45%
```

### 2. Compute and Cache Features

After loading data, compute indicators for all parameter combinations:

```python
from pathlib import Path
import pandas as pd
from src.features.cache import compute_and_cache_features

# Load processed data
df = pd.read_parquet("data/processed/JUPUSDT_1m.parquet")

# Compute features (default: stoch_k for {9, 50, 250, 750}, ATR for {3, 7, 14})
df_features = compute_and_cache_features(
    df,
    Path("data/processed/JUPUSDT_1m_features.parquet")
)
```

Or use the baseline script which will compute features automatically if missing.

### 3. Run Baseline Backtest

Test the system with a known configuration:

```bash
python scripts/run_baseline.py
```

This runs a quad-stochastic + ATR trailing stop strategy with default parameters:
- `stoch_k1=9, stoch_k2=50, stoch_k3=250, stoch_k4=750`
- `oversold=5.0, overbought=95.0`
- `atr_length=14, atr_mult=3.0`

**Example output:**
```
BACKTEST RESULTS
============================================================
Total Return: 12.34%
Max Drawdown: -5.67%
Total Trades: 45
Winning Trades: 28
Losing Trades: 17
Win Rate: 62.22%
Sharpe Ratio: 1.23
```

### 4. Parameter Search

Run multi-strategy parameter search:

```bash
# Quick test with 10% sample (5-10 minutes)
python scripts/run_parameter_search.py --trials 50 --sample 0.1

# Medium search on sample (30-60 minutes)
python scripts/run_parameter_search.py --trials 500 --sample 0.1

# Comprehensive search on full data (8-16 hours, run overnight)
python scripts/run_parameter_search.py --trials 500
```

This will:
- Test all 3 strategy types (basic, scaling, divergence)
- Generate random parameter combinations within specified bounds
- Run backtests for each
- Save results to `results/random_search_results.json` with summary statistics
- Export CSV for easy analysis
- Show progress bars with ETA

**See `BACKTEST_COMMANDS.md` for detailed command reference with time estimates.**

## Project Structure

```
JUP-Printer/
├── src/
│   ├── data/
│   │   └── load_binance_zips.py    # ZIP → DataFrame → Parquet
│   ├── features/
│   │   ├── indicators.py            # stoch, ATR, SMA, divergence
│   │   └── cache.py                 # Feature precompute + caching
│   ├── backtest/
│   │   └── engine.py                # Fast event loop, state machine
│   ├── strategies/
│   │   ├── quad_stoch_atr_trail.py      # Quad-stoch + ATR trailing
│   │   ├── quad_stoch_scaling_trail.py   # Quad-stoch + scaling ladder
│   │   └── quad_divergence_trail.py      # Quad-stoch + divergence
│   └── search/
│       └── random_search.py         # Random parameter search
├── scripts/
│   ├── smoke_test.py                # Data validation script
│   └── run_baseline.py               # Baseline backtest
├── data/
│   └── processed/                   # Processed data and features
├── results/                          # Backtest results
└── requirements.txt
```

## Strategy Types

### A) Quad-Stoch + ATR Trailing Stop
- **Entry**: All 4 stochastics in oversold (long) or overbought (short)
- **Exit**: ATR-based trailing stop
- **File**: `src/strategies/quad_stoch_atr_trail.py`

### B) Quad-Stoch + Scaling Ladder
- **Entry**: Same as A
- **Scaling**: Add to position at predefined levels (1-5 levels) using limit offsets
- **Exit**: ATR trailing stop
- **File**: `src/strategies/quad_stoch_scaling_trail.py`

### C) Quad-Stoch + Divergence Confirmation
- **Entry**: Quad extremes + divergence confirmation
  - Bullish: Price lower low, fast stoch higher low
  - Bearish: Price higher high, fast stoch lower high
- **Exit**: ATR trailing stop
- **File**: `src/strategies/quad_divergence_trail.py`

## Parameter Bounds

Default bounds for parameter search (derived from Pine Script values):

- **Stoch lengths**: k1 ~ 5-14, k2 ~ 30-90, k3 ~ 150-450, k4 ~ 500-1200
- **Oversold**: 2-12
- **Overbought**: 88-99
- **ATR period**: 2-14
- **ATR multiplier**: 2-10
- **Scaling thresholds**: Monotonic 1-3%, 2-6%, ... up to 8-14%
- **Limit offsets**: Initial 0.01-0.10%, scale 0.05-0.40%
- **Trailing activation**: 0.2-2.0% (or ATR-based)

## Candle Fill Rules

- **Buy limit**: Fills if `low <= limit_price`
- **Sell/short limit**: Fills if `high >= limit_price`
- **Stop loss**: Uses `low` for longs, `high` for shorts within candle
- **Conservative**: If both TP and SL could hit in same candle, assume worst-case

## Divergence Definition

Matches Pine Script style:

- **Bullish divergence**:
  - Price makes a lower low over lookback window
  - Fast stochastic (stoch1) makes a higher low over the same window

- **Bearish divergence**:
  - Price makes a higher high
  - Fast stochastic makes a lower high

## Performance Notes

- Uses Parquet for fast I/O
- Feature caching avoids recomputing indicators for each strategy run
- Minimal dependencies (pandas, numpy, pyarrow)
- Built-in engine (no heavyweight frameworks) for full control over fills and logic

## Next Steps

- [ ] Successive halving for parameter search
- [ ] Optuna Bayesian optimization integration
- [ ] Funding rate support
- [ ] Maker/taker fee differentiation
- [ ] More sophisticated limit order handling
- [ ] Performance profiling and optimization

## License

MIT

