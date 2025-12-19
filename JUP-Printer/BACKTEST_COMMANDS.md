# Backtest Command Reference Guide

Quick reference for running parameter searches with estimated times on a moderate laptop.

## Performance Estimates

**Assumptions:**
- Moderate laptop (4-8 CPU cores, 8-16GB RAM)
- Full dataset: ~480k rows (11 months of 1-minute data)
- Optimized engine (10-20x faster than original)

**Per-trial estimates:**
- Basic/Scaling strategy (full data): ~5-10 seconds
- Basic/Scaling strategy (10% sample): ~0.5-1 second
- Divergence strategy (pre-computed, full data): ~5-10 seconds
- Divergence strategy (pre-computed, 10% sample): ~0.5-1 second

## Quick Start Commands

### 1. Quick Smoke Test (5-10 minutes)
**Purpose:** Verify everything works, get quick results

```bash
# Test with 10% sample, 50 trials (equal distribution)
python scripts/run_parameter_search.py --trials 50 --sample 0.1

# Estimated time: 5-10 minutes
# - 17 trials basic: ~10-17 seconds
# - 17 trials scaling: ~10-17 seconds  
# - 16 trials divergence: ~10-16 seconds
# - Total: ~30-50 seconds + overhead
```

### 2. Quick Strategy-Specific Test (2-5 minutes)
**Purpose:** Test one strategy type quickly

```bash
# Test only basic strategy with sample
python scripts/run_parameter_search.py --trials 30 --sample 0.1 --distribution "basic:30"

# Estimated time: 2-3 minutes
```

### 3. Medium Search - Sample Data (30-60 minutes)
**Purpose:** Find promising parameter ranges without waiting days

```bash
# 500 trials with 10% sample
python scripts/run_parameter_search.py --trials 500 --sample 0.1

# Estimated time: 30-60 minutes
# - ~167 trials each strategy
# - ~2-3 minutes per strategy type
# - Total: ~10-15 minutes + analysis overhead
```

### 4. Medium Search - Full Data (2-4 hours)
**Purpose:** More accurate results on full dataset

```bash
# 200 trials with full data
python scripts/run_parameter_search.py --trials 200

# Estimated time: 2-4 hours
# - ~67 trials each strategy
# - ~6-11 minutes per strategy type
# - Total: ~20-35 minutes + overhead
```

### 5. Comprehensive Search - Sample First (1-2 hours)
**Purpose:** Large search on sample, then validate top performers

```bash
# 1000 trials with 10% sample
python scripts/run_parameter_search.py --trials 1000 --sample 0.1

# Estimated time: 1-2 hours
# - ~333 trials each strategy
# - ~5-10 minutes per strategy type
# - Total: ~20-40 minutes
```

### 6. Comprehensive Search - Full Data (8-16 hours)
**Purpose:** Thorough search on full dataset (run overnight)

```bash
# 500 trials with full data
python scripts/run_parameter_search.py --trials 500

# Estimated time: 8-16 hours (overnight recommended)
# - ~167 trials each strategy
# - ~15-28 minutes per strategy type
# - Total: ~1-1.5 hours + overhead
```

### 7. Focused Strategy Search (varies)
**Purpose:** Deep dive into one strategy type

```bash
# Basic strategy only, 300 trials, full data
python scripts/run_parameter_search.py --trials 300 --distribution "basic:300"

# Estimated time: 2.5-5 hours

# Scaling strategy only, 200 trials, 20% sample
python scripts/run_parameter_search.py --trials 200 --sample 0.2 --distribution "scaling:200"

# Estimated time: 20-40 minutes

# Divergence strategy only, 150 trials, full data
python scripts/run_parameter_search.py --trials 150 --distribution "divergence:150"

# Estimated time: 1.5-3 hours
```

### 8. Custom Distribution (varies)
**Purpose:** Weight certain strategies more heavily

```bash
# More basic trials, fewer divergence (divergence is slower without pre-compute)
python scripts/run_parameter_search.py --trials 500 --sample 0.1 --distribution "basic:250,scaling:150,divergence:100"

# Estimated time: 30-50 minutes
```

### 9. Validation Run (10-20 minutes)
**Purpose:** Test top 10 configs from previous search on full data

```bash
# Small focused run on full data to validate
python scripts/run_parameter_search.py --trials 20 --distribution "basic:10,scaling:5,divergence:5"

# Estimated time: 10-20 minutes
```

## Recommended Workflow

### Phase 1: Quick Exploration (Day 1)
```bash
# 1. Quick smoke test
python scripts/run_parameter_search.py --trials 50 --sample 0.1
# Time: 5-10 minutes

# 2. Review results, identify promising strategies
# Check results/random_search_results.json
```

### Phase 2: Medium Search (Day 1-2)
```bash
# 3. Medium search on sample
python scripts/run_parameter_search.py --trials 500 --sample 0.1
# Time: 30-60 minutes

# 4. Analyze top performers
# Look at profitable configs in results
```

### Phase 3: Validation (Day 2)
```bash
# 5. Test top 20 configs on full data
python scripts/run_parameter_search.py --trials 20 --distribution "basic:10,scaling:5,divergence:5"
# Time: 10-20 minutes

# 6. Or run comprehensive search overnight
python scripts/run_parameter_search.py --trials 500
# Time: 8-16 hours (run before bed)
```

## Tips for Faster Results

1. **Start with sampling:** Use `--sample 0.1` for initial exploration
2. **Focus on one strategy:** Test one strategy type at a time for faster iteration
3. **Run overnight:** Use full data searches when you can let it run 8+ hours
4. **Check progress:** Progress bars show ETA - you can estimate completion time
5. **Stop early if needed:** Ctrl+C to stop, results are saved incrementally

## Output Files

All runs create:
- `results/random_search_results.json` - Full results with summary
- `results/random_search_results.csv` - CSV for spreadsheet analysis
- `results/random_search_results_profitable.json` - Only profitable configs

## Example: Full Workflow

```bash
# Morning: Quick test
python scripts/run_parameter_search.py --trials 100 --sample 0.1
# Review results over coffee (10-15 min)

# Afternoon: Medium search
python scripts/run_parameter_search.py --trials 500 --sample 0.1
# Let it run while working (30-60 min)

# Evening: Validate top performers
python scripts/run_parameter_search.py --trials 20
# Quick validation on full data (10-20 min)

# Overnight: Comprehensive search
python scripts/run_parameter_search.py --trials 1000 --sample 0.1
# Or full data: python scripts/run_parameter_search.py --trials 500
```

## Time-Saving Tips

1. **Pre-compute features once:** Run `python scripts/test_features.py` first to cache all indicators including divergence
2. **Use sampling for exploration:** 10% sample gives 10x speedup with reasonable accuracy
3. **Focus promising strategies:** After initial search, focus on best-performing strategy types
4. **Parallel thinking:** While one search runs, analyze previous results

## Troubleshooting

**If runs are slower than expected:**
- Check if divergence is pre-computed (should see divergence columns in features)
- Verify you're using the optimized engine (should see progress bars)
- Consider using smaller sample ratio (0.05 = 5%)

**If runs are faster than expected:**
- Great! Your laptop might be more powerful than "moderate"
- You can increase trial counts accordingly

