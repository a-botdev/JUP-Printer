# Trading Fee Structure

## Overview

The backtesting engine now includes realistic trading and funding fees based on Bybit/Blofin exchange rates.

## Trading Fees

### Bybit/Blofin Perpetual Futures Fees (VIP0)

- **Maker Fee**: 0.01% (1 basis point)
  - Applied when placing limit orders that add liquidity
  - Lower fee because you're providing liquidity

- **Taker Fee**: 0.06% (6 basis points)
  - Applied when placing market orders that take liquidity
  - Higher fee because you're consuming liquidity
  - **Default**: Engine uses taker fee (conservative assumption)

### Fee Calculation

Trading fees are charged on:
- **Entry**: When opening a position
- **Exit**: When closing a position

**Example** (5x leverage, $10,000 position):
- Entry fee: $10,000 × 0.06% = $6.00
- Exit fee: $10,000 × 0.06% = $6.00
- **Total trading fees**: $12.00 per round trip

## Funding Fees (Borrowing Costs)

### How Funding Works

- Funding fees are charged **every 8 hours** for leveraged positions
- Fee is applied to the **notional value** (leveraged position size)
- Can be positive (you pay) or negative (you receive)
- Typical range: 0.01-0.1% per 8 hours

### Default Funding Rate

- **Default**: 0.01% per 8 hours (1 basis point)
- This is a conservative estimate for typical market conditions

### Funding Fee Calculation

For positions held < 24 hours:

| Hours Held | Funding Periods | Total Funding Fee |
|------------|----------------|-------------------|
| 0-8 hours  | 1 period       | 0.01% of notional |
| 8-16 hours | 2 periods      | 0.02% of notional |
| 16-24 hours| 3 periods      | 0.03% of notional |

**Example** (5x leverage, $10,000 position, held 12 hours):
- Notional value: $10,000 × 5 = $50,000
- Funding periods: 2 (12 hours / 8 = 1.5, rounded up to 2)
- Funding fee: $50,000 × 0.01% × 2 = $10.00

### Total Cost Example

**Scenario**: 5x leverage, $10,000 position, held 12 hours

1. **Entry trading fee**: $10,000 × 0.06% = $6.00
2. **Exit trading fee**: $10,000 × 0.06% = $6.00
3. **Funding fee**: $50,000 × 0.01% × 2 = $10.00
4. **Total fees**: $22.00

**Impact on profitability**:
- For a $100 profit trade: Net = $100 - $22 = $78 (22% fee impact)
- For a $50 profit trade: Net = $50 - $22 = $28 (44% fee impact)
- For a $20 profit trade: Net = $20 - $22 = -$2 (unprofitable due to fees)

## Key Insights

### 1. Fee Impact Increases with Leverage

Higher leverage = larger notional = higher funding fees

**Example**:
- 1x leverage, $10,000 position: Funding fee = $10,000 × 0.01% × 2 = $2.00
- 5x leverage, $10,000 position: Funding fee = $50,000 × 0.01% × 2 = $10.00

### 2. Short Holding Times Minimize Funding Fees

- Positions held < 8 hours: Only 1 funding period
- Positions held 8-16 hours: 2 funding periods
- Positions held 16-24 hours: 3 funding periods

**Strategy implication**: Quick in-and-out trades minimize funding costs.

### 3. Trading Fees Are Fixed Per Trade

- Entry + Exit = 0.12% total (with taker fees)
- This is a fixed cost regardless of holding time
- More trades = more trading fees

### 4. Minimum Profit Threshold

To be profitable after fees (5x leverage, 12-hour hold):
- Minimum profit needed: ~$22-25 (to cover fees)
- This means trades need to move ~0.22-0.25% in your favor just to break even

## Configuration

### In Backtest Engine

```python
engine = BacktestEngine(
    df,
    initial_capital=10000,
    leverage=5.0,
    taker_fee_bps=6.0,      # 0.06% taker fee
    maker_fee_bps=1.0,      # 0.01% maker fee
    funding_fee_bps_per_8h=1.0  # 0.01% per 8 hours
)
```

### In Parameter Search Scripts

The `run_tp_sl_search.py` script automatically uses Bybit/Blofin fees:
- Taker fee: 0.06%
- Maker fee: 0.01%
- Funding fee: 0.01% per 8 hours

## Fee Comparison

| Exchange | Maker Fee | Taker Fee | Funding (per 8h) |
|----------|-----------|-----------|-------------------|
| Bybit/Blofin | 0.01% | 0.06% | 0.01-0.1% |
| Binance | 0.02% | 0.04% | 0.01-0.1% |
| OKX | 0.02% | 0.05% | 0.01-0.1% |

**Note**: We use Bybit/Blofin rates as they're competitive and commonly used.

## Impact on Strategy Performance

### Before Fees
- Strategy shows 10% return
- Looks profitable

### After Fees (Realistic)
- Trading fees: -0.12% per trade
- Funding fees: -0.01-0.03% per trade (for < 24h holds)
- **Net return**: ~8-9% (fees reduce returns by 10-20%)

### Key Takeaway

Fees significantly impact profitability, especially for:
- High-frequency strategies (many trades)
- High leverage (larger notional = more funding fees)
- Small profit targets (fees eat into profits)

**Recommendation**: Always factor fees into your strategy design and backtesting.
