# Quick Start Guide - JUP-Printer Backtesting System

## Overview

This guide provides quick command examples for common backtesting scenarios. The system is optimized for speed with pre-computed features and supports:
- **Time period filtering** (1m, 2m, 3m, 6m, full)
- **Leverage** (1x-10x)
- **Position sizing** (max position limits)
- **Scaling strategies** (up to 5 scale-ins with 50% increments)
- **Fast parameter search** (hundreds of thousands of trials)

## Setup (One-Time)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Process data (loads ZIP files, creates Parquet)
python scripts/smoke_test.py --data_dir .

# 3. Compute and cache all features (do this once, takes 5-10 minutes)
python scripts/test_features.py
```

## Common Commands

### Quick 2-Month Test ($1000 account, $200 max position)

```bash
# Using preset (recommended)
python scripts/run_backtest.py --preset quick_test

# Custom command
python scripts/run_backtest.py \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --strategy scaling
```

### Standard Parameter Search (2 months, 100 trials)

```bash
# Quick search with 10% sample (2-5 minutes)
python scripts/run_parameter_search.py \
    --trials 100 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --sample 0.1

# Full search on 2-month data (10-20 minutes)
python scripts/run_parameter_search.py \
    --trials 500 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5
```

### Test Different Leverage Levels

```bash
# Test 5x leverage
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5

# Test 10x leverage
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 10

# Test multiple leverage levels (randomized per trial)
python scripts/run_parameter_search.py \
    --trials 500 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200
    # leverage will be randomized (1x, 5x-10x)
```

### Scaling Strategy Testing

```bash
# Test scaling strategy with custom initial position size
python scripts/run_backtest.py \
    --strategy scaling \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --initial-position-size 100

# Parameter search for scaling strategy
python scripts/run_parameter_search.py \
    --trials 300 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --distribution "scaling:300"
```

### Compare Time Periods

```bash
# 1 month test
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 1m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5

# 3 month test
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 3m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5

# 6 month test
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 6m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5
```

### Large-Scale Parameter Search

```bash
# 10,000 trials on 2-month data (estimated 2-4 hours)
python scripts/run_parameter_search.py \
    --trials 10000 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5

# 100,000 trials with sampling (estimated 4-8 hours)
python scripts/run_parameter_search.py \
    --trials 100000 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --sample 0.1
```

## Preset Configurations

List all available presets:
```bash
python scripts/run_backtest.py --list-presets
```

Use a preset:
```bash
python scripts/run_backtest.py --preset quick_test
python scripts/run_backtest.py --preset standard_test
python scripts/run_backtest.py --preset scaling_test
```

## Time Estimates

**Per-trial estimates (2-month data, moderate PC):**
- Basic strategy: ~0.5-1 second
- Scaling strategy: ~0.5-1 second
- Divergence strategy: ~0.5-1 second

**Full dataset (11 months):**
- Per trial: ~5-10 seconds
- 500 trials: ~40-80 minutes
- 5000 trials: ~7-14 hours

**With 10% sampling:**
- 10x speedup
- 500 trials: ~4-8 minutes
- 5000 trials: ~40-80 minutes

## Recommended Workflow

### Phase 1: Quick Exploration (Day 1)
```bash
# 1. Quick test with preset
python scripts/run_backtest.py --preset quick_test

# 2. Small parameter search on sample
python scripts/run_parameter_search.py \
    --trials 100 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --sample 0.1
```

### Phase 2: Strategy Development (Day 1-2)
```bash
# 3. Focus on promising strategy (e.g., scaling)
python scripts/run_parameter_search.py \
    --trials 500 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5 \
    --distribution "scaling:500"
```

### Phase 3: Validation (Day 2-3)
```bash
# 4. Test top configs on full 2-month data
python scripts/run_parameter_search.py \
    --trials 50 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5

# 5. Test on longer periods
python scripts/run_parameter_search.py \
    --trials 200 \
    --time-period 6m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5
```

### Phase 4: Large-Scale Search (Overnight)
```bash
# 6. Large search (run overnight)
python scripts/run_parameter_search.py \
    --trials 10000 \
    --time-period 2m \
    --capital 1000 \
    --max-position 200 \
    --leverage 5
```

## Key Parameters

### Account Settings
- `--capital 1000`: Starting capital in USD
- `--max-position 200`: Maximum position size in USD
- `--leverage 5`: Leverage multiplier (5x = 5.0)

### Time Periods
- `--time-period 1m`: 1 month from start
- `--time-period 2m`: 2 months from start (recommended for testing)
- `--time-period 3m`: 3 months from start
- `--time-period 6m`: 6 months from start
- `--time-period full`: Full 11-month dataset

### Strategies
- `basic`: Quad-stoch + ATR trailing stop
- `scaling`: Quad-stoch + scaling ladder + ATR trailing stop
- `divergence`: Quad-stoch + divergence confirmation + ATR trailing stop

### Speed Options
- `--sample 0.1`: Use 10% of data (10x speedup, good for exploration)
- `--trials 100`: Number of parameter combinations to test

## Output Files

All results are saved to `results/` directory:
- `random_search_results.json`: Full results with summary
- `random_search_results.csv`: CSV for spreadsheet analysis
- `random_search_results_profitable.json`: Only profitable configs

## Tips

1. **Start with presets**: Use `--preset quick_test` to get started quickly
2. **Use sampling for exploration**: `--sample 0.1` gives 10x speedup
3. **Focus on 2-month tests**: Usually sufficient for strategy development
4. **Run large searches overnight**: Use full data for final validation
5. **Check results frequently**: Review `results/random_search_results_profitable.json`

## Troubleshooting

**"Features file not found"**
```bash
python scripts/test_features.py
```

**"Data file not found"**
```bash
python scripts/smoke_test.py --data_dir .
```

**Slow performance**
- Use `--sample 0.1` for faster testing
- Use `--time-period 2m` instead of full dataset
- Reduce `--trials` count

**Memory issues**
- Use smaller time periods
- Use sampling
- Process results in batches
