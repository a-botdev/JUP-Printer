# Simplified Fee Structure

## Overview

The backtesting engine uses a **simplified fee structure: 0.08% per transaction** (buy or sell).

This single fee includes both trading fees and funding fees, making calculations simple and realistic.

## Fee Breakdown

### Per Transaction: 0.08%

Includes:
- **Trading fee**: 0.06% (taker/market order fee on Blofin)
- **Funding fee**: 0.02% (assumes ~16 hour max hold = 2 funding periods)

### Round Trip: 0.16%

- **Entry**: 0.08% (when opening position)
- **Exit**: 0.08% (when closing position)
- **Total**: 0.16% per complete trade

## Why This Structure?

1. **Blofin DPI Trading**: Always uses market orders (taker fees)
2. **No Limit Orders**: Can't place limit orders, so always pay taker fee
3. **Funding Fee**: Assumes positions held < 16 hours (2 funding periods)
4. **Simplified**: One fee per transaction instead of complex calculations

## Fee Calculation Examples

### Example 1: $10,000 Position, 5x Leverage

**Entry:**
- Notional: $10,000 × 5 = $50,000
- Entry fee: $50,000 × 0.08% = $40.00

**Exit (after 12 hours):**
- Notional: $50,000 (assuming same price)
- Exit fee: $50,000 × 0.08% = $40.00

**Total fees**: $80.00 per round trip

### Example 2: $1,000 Position, 5x Leverage

**Entry:**
- Notional: $1,000 × 5 = $5,000
- Entry fee: $5,000 × 0.08% = $4.00

**Exit:**
- Exit fee: $5,000 × 0.08% = $4.00

**Total fees**: $8.00 per round trip

## Impact on Profitability

### Minimum Profit Threshold

To break even after fees (5x leverage, $10,000 position):
- **Minimum profit needed**: ~$80 (to cover 0.16% round trip fees)
- **As % of position**: 0.16% of notional value

### Fee Impact by Trade Size

| Position Size | Leverage | Notional | Entry Fee | Exit Fee | Total Fees |
|---------------|----------|----------|-----------|----------|------------|
| $1,000        | 5x       | $5,000   | $4.00     | $4.00    | $8.00      |
| $5,000        | 5x       | $25,000  | $20.00    | $20.00   | $40.00     |
| $10,000       | 5x       | $50,000  | $40.00    | $40.00   | $80.00     |
| $20,000       | 5x       | $100,000 | $80.00    | $80.00   | $160.00    |

## Key Insights

### 1. Fees Scale with Leverage

Higher leverage = larger notional = higher fees

**Example**:
- 1x leverage, $10,000: Fees = $10,000 × 0.16% = $16.00
- 5x leverage, $10,000: Fees = $50,000 × 0.16% = $80.00

### 2. Fixed Fee Per Transaction

- Same fee regardless of holding time (up to 16 hours)
- No need to track funding periods
- Simple and predictable

### 3. Conservative Estimate

The 0.08% fee is slightly conservative:
- Actual trading fee: 0.06%
- Actual funding (16h): ~0.02%
- **Total**: 0.08% (rounded up slightly for safety)

### 4. Minimum Profit Requirements

Trades need to move enough to cover fees:
- **5x leverage**: Need ~0.16% move just to break even
- **Small moves**: May be unprofitable after fees
- **Strategy implication**: Focus on trades with larger profit potential

## Configuration

### Default (Automatic)

The engine automatically uses 0.08% per transaction:

```python
engine = BacktestEngine(
    df,
    initial_capital=10000,
    leverage=5.0
    # fee_bps defaults to 8.0 (0.08%)
)
```

### Custom Fee (if needed)

```python
engine = BacktestEngine(
    df,
    initial_capital=10000,
    leverage=5.0,
    fee_bps=8.0  # 0.08% per transaction
)
```

## Comparison to Other Exchanges

| Exchange | Trading Fee | Funding (16h) | Total Per Transaction |
|----------|-------------|---------------|----------------------|
| **Blofin** | 0.06% | 0.02% | **0.08%** |
| Bybit | 0.06% | 0.02% | 0.08% |
| Binance | 0.04% | 0.02% | 0.06% |
| OKX | 0.05% | 0.02% | 0.07% |

**Note**: We use Blofin rates as they match the DPI trading integration.

## Strategy Implications

### 1. Fee-Aware Entry/Exit

- Factor in 0.16% round trip cost
- Ensure profit targets account for fees
- Avoid overtrading (each trade costs 0.16%)

### 2. Position Sizing

- Larger positions = higher absolute fees
- But fee % stays the same (0.08% per transaction)
- Consider fee impact when sizing positions

### 3. Profit Targets

- Minimum profit target: > 0.2% to account for fees
- Recommended: > 0.5% for good risk/reward
- Small moves (< 0.2%) may be unprofitable

### 4. Win Rate Requirements

With 0.16% round trip fees:
- Need > 50% win rate if avg win = avg loss
- Need > 40% win rate if avg win = 2× avg loss
- Fees reduce overall profitability

## Summary

- **Fee per transaction**: 0.08%
- **Round trip fee**: 0.16%
- **Includes**: Trading (0.06%) + Funding (0.02%)
- **Simple**: One fee, no complex calculations
- **Realistic**: Based on Blofin DPI trading rates

All backtests now automatically include these fees in profitability calculations.
