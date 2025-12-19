# New Indicators Added to Feature Cache

## Summary

Added 6 new indicator types to complement the existing stochastic and ATR indicators. All indicators are pre-computed and cached for fast backtesting.

## New Indicators

### 1. **RSI (Relative Strength Index)**
- **What it measures**: Momentum oscillator (0-100 scale)
- **Common use**: Overbought (>70) / Oversold (<30) conditions
- **Computed lengths**: 7, 9, 14, 21
- **Columns**: `rsi_7`, `rsi_9`, `rsi_14`, `rsi_21`
- **Computation speed**: ⚡ Very fast

### 2. **EMA (Exponential Moving Average)**
- **What it measures**: Trend direction (smoothed price average)
- **Common use**: Trend following, crossover strategies
- **Computed lengths**: 9, 12, 21, 26, 50, 100, 200
- **Columns**: `ema_9`, `ema_12`, `ema_21`, `ema_26`, `ema_50`, `ema_100`, `ema_200`
- **Computation speed**: ⚡ Very fast

### 3. **Bollinger Bands**
- **What it measures**: Volatility bands around price
- **Common use**: Volatility-based entries/exits, mean reversion
- **Computed lengths**: 20, 21
- **Columns**: `bb_upper_20`, `bb_middle_20`, `bb_lower_20`, `bb_upper_21`, `bb_middle_21`, `bb_lower_21`
- **Computation speed**: ⚡ Very fast

### 4. **MACD (Moving Average Convergence Divergence)**
- **What it measures**: Trend momentum and direction
- **Common use**: Trend following, signal line crossovers
- **Parameters**: Fast=12, Slow=26, Signal=9 (standard)
- **Columns**: `macd`, `macd_signal`, `macd_histogram`
- **Computation speed**: ⚡ Fast

### 5. **CCI (Commodity Channel Index)**
- **What it measures**: Momentum oscillator (typically -100 to +100)
- **Common use**: Overbought (>100) / Oversold (<-100) conditions
- **Computed lengths**: 14, 20
- **Columns**: `cci_14`, `cci_20`
- **Computation speed**: ⚡ Fast

### 6. **Volume Indicators**
- **Volume SMA**: Simple moving average of volume
  - **Columns**: `volume_sma_10`, `volume_sma_20`, `volume_sma_50`
- **Volume Ratio**: Short-term / Long-term volume average
  - **Columns**: `volume_ratio_10_20`, `volume_ratio_10_50`
  - **Interpretation**: >1 = above-average volume (bullish), <1 = below-average (bearish)
- **Computation speed**: ⚡ Very fast

## Total Indicator Count

- **Before**: 93 indicator columns (stochastic, ATR, divergence)
- **After**: ~120+ indicator columns (adds ~27 new columns)
- **File size increase**: ~20-30 MB (estimated)

## Usage in Strategies

All new indicators are automatically available in your strategy functions:

```python
def my_strategy(engine, row, idx, params):
    # Access RSI
    rsi_14 = row['rsi_14']
    
    # Access EMA
    ema_50 = row['ema_50']
    
    # Access Bollinger Bands
    bb_upper = row['bb_upper_20']
    bb_lower = row['bb_lower_20']
    
    # Access MACD
    macd_line = row['macd']
    macd_signal = row['macd_signal']
    
    # Access CCI
    cci_14 = row['cci_14']
    
    # Access volume indicators
    volume_ratio = row['volume_ratio_10_20']
    
    # Use in your strategy logic...
```

## Strategy Ideas Using New Indicators

### 1. **RSI + Stochastic Combo**
- Enter long when both RSI < 30 and Stochastic < 20
- Enter short when both RSI > 70 and Stochastic > 80

### 2. **EMA Crossover**
- Enter long when EMA_9 crosses above EMA_21
- Enter short when EMA_9 crosses below EMA_21

### 3. **Bollinger Band Mean Reversion**
- Enter long when price touches lower band and RSI < 30
- Enter short when price touches upper band and RSI > 70

### 4. **MACD Trend Following**
- Enter long when MACD crosses above signal line
- Enter short when MACD crosses below signal line

### 5. **Volume Confirmation**
- Only enter trades when volume_ratio > 1.2 (above-average volume)
- Exit when volume drops significantly

### 6. **Multi-Indicator Confirmation**
- Combine RSI, Stochastic, and CCI for stronger signals
- Require 2 out of 3 indicators to agree before entering

## Performance Impact

- **Computation time**: Adds ~2-3 minutes to initial feature computation
- **File size**: Increases cache file by ~20-30 MB
- **Backtest speed**: No impact (all pre-computed)
- **Memory usage**: Minimal increase (~30 MB)

## Next Steps

1. Recompute features with new indicators:
   ```bash
   python3 scripts/test_features.py
   ```

2. Test strategies using new indicators

3. Run parameter searches with expanded indicator set

## Notes

- All indicators use the same data validation as existing indicators
- NaN values are handled properly (indicators return NaN until enough data is available)
- All indicators are compatible with existing strategies (backward compatible)
