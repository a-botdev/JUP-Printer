# Take Profit / Stop Loss / Trailing Stop Parameter Search Guide

## Overview

This guide explains how to run comprehensive parameter searches for optimal TP/SL/trailing stop configurations with 5x leverage and liquidation risk.

## Features

### ✅ Implemented Features

1. **Take Profit (TP)**: Fixed profit target as % of entry price
2. **Stop Loss (SL)**: Fixed loss limit as % of entry price  
3. **Trailing Stop**: ATR-based trailing stop with activation threshold
4. **Liquidation Logic**: Automatic position closure when loss exceeds maintenance margin
5. **5x Leverage**: Simulated leverage with proper risk management
6. **Exit Reason Tracking**: Track why each trade exited (TP, SL, trailing, liquidation)

### Exit Priority Order

1. **Liquidation** (highest priority) - Position closed due to excessive loss
2. **Stop Loss** - Fixed loss limit hit
3. **Take Profit** - Fixed profit target hit
4. **Trailing Stop** - ATR-based trailing stop triggered

## Parameter Combinations Tested

The search tests comprehensive combinations of:

- **ATR Lengths**: 7, 14, 21
- **ATR Multipliers**: 2.0, 2.5, 3.0, 3.5, 4.0, 5.0
- **Stop Loss %**: None, 1.0%, 1.5%, 2.0%, 2.5%, 3.0%, 4.0%, 5.0%
- **Take Profit %**: None, 2.0%, 3.0%, 4.0%, 5.0%, 6.0%, 8.0%, 10.0%, 15.0%
- **Trailing Activation %**: None, 0.5%, 1.0%, 1.5%, 2.0%

**Total combinations**: ~6,480

## Usage

### Quick Test (10-30 minutes)

```bash
# Test 100 random combinations on 2-month data
python3 scripts/run_tp_sl_search.py --trials 100 --time-period 2m

# Test 10% sample of all combinations
python3 scripts/run_tp_sl_search.py --sample 0.1 --time-period 2m
```

### Medium Search (2-4 hours)

```bash
# Test 500 combinations on 2-month data
python3 scripts/run_tp_sl_search.py --trials 500 --time-period 2m

# Test 500 combinations on 3-month data
python3 scripts/run_tp_sl_search.py --trials 500 --time-period 3m
```

### Overnight Comprehensive Search (8-16 hours)

```bash
# Test ALL combinations on 2-month data (recommended for overnight)
python3 scripts/run_tp_sl_search.py --trials 0 --time-period 2m

# Test ALL combinations on full dataset (very long)
python3 scripts/run_tp_sl_search.py --trials 0 --time-period full
```

### Custom Configuration

```bash
# Custom capital and leverage
python3 scripts/run_tp_sl_search.py \
    --trials 500 \
    --time-period 2m \
    --capital 10000 \
    --leverage 5.0 \
    --max-position 2000

# Test on 6-month data with position limit
python3 scripts/run_tp_sl_search.py \
    --trials 0 \
    --time-period 6m \
    --max-position 2000
```

## Output Files

Results are saved to:
- **JSON**: `results/tp_sl_search_results.json` - Full results with all parameters
- **CSV**: `results/tp_sl_search_results.csv` - Easy to analyze in Excel/spreadsheet

### Intermediate Saves

Every 100 trials, intermediate results are saved to:
- `results/tp_sl_search_intermediate_100.json`
- `results/tp_sl_search_intermediate_200.json`
- etc.

This allows you to recover progress if the run is interrupted.

## Understanding Results

### Key Metrics

- **total_return_pct**: Total return as percentage
- **total_trades**: Number of trades executed
- **win_rate**: Percentage of winning trades
- **max_drawdown**: Maximum drawdown percentage
- **sharpe_ratio**: Risk-adjusted return metric
- **liquidation_count**: Number of trades liquidated (bad!)
- **stop_loss_count**: Number of trades stopped out
- **take_profit_count**: Number of trades that hit TP
- **trailing_stop_count**: Number of trades exited via trailing stop

### Exit Reason Analysis

Track which exit method is most common:
- **Liquidation**: Too many = need tighter stop loss
- **Stop Loss**: Good risk management
- **Take Profit**: Good profit capture
- **Trailing Stop**: Good for letting winners run

## Liquidation Risk

With 5x leverage, liquidation occurs when:
- **Long**: Price drops ~18% from entry (90% of 20% maintenance margin)
- **Short**: Price rises ~18% from entry

**Key Insight**: Stop losses should be tighter than liquidation threshold to avoid forced exits.

## Recommended Workflow

### Phase 1: Quick Exploration (Day 1)
```bash
# Test 100 combinations to get a feel
python3 scripts/run_tp_sl_search.py --trials 100 --time-period 2m
```

### Phase 2: Focused Testing (Day 1-2)
```bash
# Test 500 combinations on 2-month data
python3 scripts/run_tp_sl_search.py --trials 500 --time-period 2m
```

### Phase 3: Comprehensive Search (Overnight)
```bash
# Test all combinations on 2-month data
python3 scripts/run_tp_sl_search.py --trials 0 --time-period 2m
```

### Phase 4: Validation (Day 2-3)
```bash
# Test top configs on longer periods
python3 scripts/run_tp_sl_search.py --trials 50 --time-period 6m
```

## Parameter Recommendations

Based on initial analysis:

### Conservative (Low Liquidation Risk)
- **Stop Loss**: 1.5-2.5%
- **Take Profit**: 3-5%
- **ATR Multiplier**: 3.0-4.0
- **Trailing Activation**: 1.0-1.5%

### Balanced
- **Stop Loss**: 2.0-3.0%
- **Take Profit**: 4-8%
- **ATR Multiplier**: 2.5-3.5
- **Trailing Activation**: 0.5-1.5%

### Aggressive (Higher Risk/Reward)
- **Stop Loss**: 3.0-5.0%
- **Take Profit**: 6-15%
- **ATR Multiplier**: 2.0-3.0
- **Trailing Activation**: None or 0.5%

## Tips

1. **Start with 2-month data** - Usually sufficient for strategy development
2. **Monitor liquidation count** - Should be < 5% of trades
3. **Balance TP/SL ratio** - Aim for 1.5:1 to 2:1 (TP should be larger than SL)
4. **Use trailing stops** - Let winners run, cut losers quickly
5. **Check intermediate results** - Review progress every few hours

## Troubleshooting

**"No profitable configurations found"**
- Try wider parameter ranges
- Check if entry conditions are too strict
- Verify data quality

**"Too many liquidations"**
- Tighten stop loss ranges
- Reduce leverage (if testing different levels)
- Check if entry timing is poor

**"Results file not found"**
- Check `results/` directory exists
- Verify write permissions
- Check disk space

## Next Steps

After finding optimal TP/SL configurations:
1. Test on out-of-sample data (different time periods)
2. Combine with scaling strategies (martingale)
3. Test different leverage levels
4. Optimize entry parameters with fixed exit strategy
