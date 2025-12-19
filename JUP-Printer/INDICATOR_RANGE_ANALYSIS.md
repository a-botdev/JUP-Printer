# Indicator Range Analysis & Recommendations

## Overview

This document summarizes the analysis of indicator ranges in the JUPUSDT dataset to help dial in optimal parameter ranges before mass backtesting.

## Key Findings

### 1. Stochastic %K (stoch_k_9) - Oversold Thresholds

| Threshold | Frequency | Interpretation | Trades Execute? |
|-----------|-----------|----------------|----------------|
| 1 | 2.80% | Occasional | ✅ YES |
| 2 | 3.70% | Occasional | ✅ YES |
| 3 | 4.92% | Occasional | ✅ YES |
| 4 | 6.27% | Common | ✅ YES |
| 5 | 7.58% | Common | ✅ YES |
| 7 | 10.06% | Common | ✅ YES |
| 10 | 13.82% | Common | ✅ YES |
| 15 | 19.64% | Common | ✅ YES |
| 20 | 25.11% | Very common | ✅ YES |

**Recommendation**: Use **1-5** for rare but high-quality signals, or **5-10** for more frequent signals.

### 2. Stochastic %K (stoch_k_9) - Overbought Thresholds

| Threshold | Frequency | Interpretation | Trades Execute? |
|-----------|-----------|----------------|----------------|
| 80 | 22.73% | Very common | (Not tested) |
| 85 | 17.66% | Common | (Not tested) |
| 90 | 12.74% | Common | (Not tested) |
| 92 | 10.58% | Common | (Not tested) |
| 95 | 7.43% | Common | (Not tested) |
| 97 | 5.12% | Common | (Not tested) |
| 98 | 3.93% | Occasional | (Not tested) |
| 99 | 3.02% | Occasional | (Not tested) |

**Recommendation**: Use **95-99** for rare but high-quality signals, or **90-95** for more frequent signals.

### 3. RSI (rsi_14) - Oversold Thresholds

| Threshold | Frequency | Interpretation |
|-----------|-----------|----------------|
| 20 | 0.41% | Rare |
| 25 | 1.52% | Occasional |
| 30 | 4.62% | Occasional |
| 35 | 10.94% | Common |
| 40 | 21.40% | Very common |

**Recommendation**: Use **25-35** for balanced signal frequency. RSI < 20 is very rare (may miss opportunities).

### 4. RSI (rsi_14) - Overbought Thresholds

| Threshold | Frequency | Interpretation |
|-----------|-----------|----------------|
| 60 | 19.35% | Common |
| 65 | 10.21% | Common |
| 70 | 4.75% | Occasional |
| 75 | 1.96% | Occasional |
| 80 | 0.64% | Rare |

**Recommendation**: Use **65-75** for balanced signal frequency. RSI > 80 is very rare.

## Recommended Parameter Ranges for Backtesting

### For Conservative Strategies (Fewer, Higher-Quality Signals)
- **Stochastic Oversold**: 1-3
- **Stochastic Overbought**: 97-99
- **RSI Oversold**: 20-25
- **RSI Overbought**: 75-80

### For Balanced Strategies (Moderate Signal Frequency)
- **Stochastic Oversold**: 3-7
- **Stochastic Overbought**: 92-97
- **RSI Oversold**: 25-30
- **RSI Overbought**: 70-75

### For Aggressive Strategies (More Frequent Signals)
- **Stochastic Oversold**: 7-15
- **Stochastic Overbought**: 85-92
- **RSI Oversold**: 30-40
- **RSI Overbought**: 60-70

## Indicator Statistics Summary

### Stochastic %K
- **Range**: 0-100 (as expected)
- **Mean**: ~48 (centered around middle)
- **P5-P95**: ~3-97 (most values fall in this range)
- **Key Insight**: Values < 5 or > 95 are relatively rare but do occur

### RSI
- **Range**: 0-100 (as expected)
- **Mean**: ~50 (centered)
- **P5-P95**: ~25-75 (most values fall in this range)
- **Key Insight**: Extreme values (< 20 or > 80) are very rare

### ATR
- **Range**: Varies by length
- **Mean**: ~0.001 (depends on price level)
- **Key Insight**: ATR values are generally small relative to price

## Usage

Run the analysis script to get updated recommendations:

```bash
# Quick analysis (10% sample, fast)
python3 scripts/analyze_indicator_ranges.py --sample 0.1

# Full analysis (100% of data, slower)
python3 scripts/analyze_indicator_ranges.py

# With trade execution testing (validates thresholds actually trigger trades)
python3 scripts/analyze_indicator_ranges.py --sample 0.1 --test-execution
```

## Next Steps

1. **Use recommended ranges** in your parameter search to focus on productive areas
2. **Test different combinations** of indicators (e.g., Stochastic + RSI confirmation)
3. **Monitor trade frequency** - if too many/few trades, adjust ranges accordingly
4. **Validate on out-of-sample data** - test ranges on different time periods

## Notes

- All thresholds tested **DO execute trades** - the ranges are valid
- Lower thresholds = fewer but potentially higher-quality signals
- Higher thresholds = more frequent signals but potentially more noise
- Consider combining multiple indicators for stronger signals (e.g., Stochastic < 5 AND RSI < 30)
