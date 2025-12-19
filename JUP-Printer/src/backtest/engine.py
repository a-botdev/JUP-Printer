"""
Fast backtesting engine with event loop and state machine.
"""
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum


class PositionSide(Enum):
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"


@dataclass
class Trade:
    """Represents a completed trade."""
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    side: PositionSide
    entry_price: float
    exit_price: float
    quantity: float
    pnl: float
    pnl_pct: float
    fee_paid: float
    exit_reason: str


@dataclass
class Position:
    """Current position state."""
    side: PositionSide = PositionSide.FLAT
    entry_price: float = 0.0
    entry_time: Optional[pd.Timestamp] = None
    quantity: float = 0.0
    trailing_stop: Optional[float] = None
    trailing_take_profit: Optional[float] = None
    trailing_activation_price: Optional[float] = None  # Price that activates trailing
    stop_loss: Optional[float] = None  # Fixed stop loss price
    take_profit: Optional[float] = None  # Fixed take profit price
    scale_count: int = 0  # Number of times we've scaled into the position
    initial_position_size: float = 0.0  # Size of first entry for scaling calculations


@dataclass
class BacktestResult:
    """Results from a backtest run."""
    trades: List[Trade] = field(default_factory=list)
    equity_curve: pd.Series = field(default_factory=lambda: pd.Series(dtype='float64'))
    total_return: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    win_rate: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0


class BacktestEngine:
    """
    Fast backtesting engine with candle-by-candle processing.
    
    Candle fill rules:
    - Buy limit: fills if low <= limit_price
    - Sell/short limit: fills if high >= limit_price
    - Stop loss: uses low for longs, high for shorts
    - If both TP and SL could hit in same candle, use worst-case (conservative)
    """
    
    def __init__(
        self,
        data: pd.DataFrame,
        initial_capital: float = 10000.0,
        fee_bps: float = None,  # Default: Bybit/Blofin rates
        maker_fee_bps: Optional[float] = None,
        taker_fee_bps: Optional[float] = None,
        leverage: float = 1.0,  # Leverage multiplier (1.0 = no leverage)
        max_position_size: Optional[float] = None,  # Max position size in dollars
        time_period: Optional[str] = None,  # Filter: '1m', '2m', '3m', '6m', 'full'
        funding_fee_bps_per_8h: Optional[float] = None  # Funding fee per 8 hours (default: 1 bps = 0.01%)
    ):
        """
        Initialize backtest engine.
        
        Args:
            data: DataFrame with OHLCV data and indicators
            initial_capital: Starting capital
            fee_bps: Fixed fee in basis points (if maker/taker not specified, default: 6 bps = Bybit taker)
            maker_fee_bps: Maker fee in basis points (default: 1 bps = 0.01% for Bybit/Blofin)
            taker_fee_bps: Taker fee in basis points (default: 6 bps = 0.06% for Bybit/Blofin)
            leverage: Leverage multiplier (1.0 = no leverage, 5.0 = 5x leverage)
            max_position_size: Maximum position size in dollars (None = no limit)
            time_period: Filter data by time period ('1m', '2m', '3m', '6m', 'full' or None)
            funding_fee_bps_per_8h: Funding fee per 8 hours in basis points (default: 1 bps = 0.01%)
        """
        # Filter data by time period if specified
        if time_period and time_period != 'full':
            data = self._filter_time_period(data, time_period)
        
        self.data = data.copy()
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.leverage = leverage
        self.max_position_size = max_position_size
        
        # Fee handling - Default to Bybit/Blofin rates
        # Bybit/Blofin perpetual futures fees:
        # - Maker: 0.01% (1 bps) for VIP0
        # - Taker: 0.06% (6 bps) for VIP0
        if maker_fee_bps is not None and taker_fee_bps is not None:
            self.maker_fee_bps = maker_fee_bps
            self.taker_fee_bps = taker_fee_bps
            self.use_maker_taker = True
        else:
            # Default to taker fee if not specified (conservative - assumes market orders)
            self.fee_bps = fee_bps if fee_bps is not None else 6.0  # 0.06% = Bybit/Blofin taker fee
            self.use_maker_taker = False
        
        # Funding fee (borrowing cost for leveraged positions)
        # Default: 1 bps per 8 hours = 0.01% per 8 hours
        # For positions held < 24 hours: typically 0.03-0.09% total (3 funding periods max)
        self.funding_fee_bps_per_8h = funding_fee_bps_per_8h if funding_fee_bps_per_8h is not None else 1.0
        
        self.position = Position()
        self.trades: List[Trade] = []
        self.equity_curve = []
        
        # Required columns
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        missing = [c for c in required_cols if c not in data.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        # Convert DataFrame to numpy arrays for fast access
        # Store index separately for timestamp access
        self.data_index = data.index.values
        self.n_rows = len(data)
        
        # Convert key columns to numpy arrays
        self.data_open = data['open'].values
        self.data_high = data['high'].values
        self.data_low = data['low'].values
        self.data_close = data['close'].values
        self.data_volume = data['volume'].values
        
        # Store all other columns as arrays for fast access
        self.data_arrays = {}
        for col in data.columns:
            if col not in ['open', 'high', 'low', 'close', 'volume']:
                self.data_arrays[col] = data[col].values
        
        # Keep reference to original DataFrame for strategies that need it
        self.data_df = data
    
    def _filter_time_period(self, data: pd.DataFrame, period: str) -> pd.DataFrame:
        """Filter data by time period from the start."""
        if not isinstance(data.index, pd.DatetimeIndex):
            raise ValueError("Data index must be DatetimeIndex for time filtering")
        
        start_date = data.index.min()
        
        period_map = {
            '1m': pd.DateOffset(months=1),
            '2m': pd.DateOffset(months=2),
            '3m': pd.DateOffset(months=3),
            '6m': pd.DateOffset(months=6),
        }
        
        if period not in period_map:
            raise ValueError(f"Unknown time period: {period}. Use '1m', '2m', '3m', '6m', or 'full'")
        
        end_date = start_date + period_map[period]
        filtered = data[(data.index >= start_date) & (data.index < end_date)]
        
        return filtered
    
    def _calculate_fee(self, notional: float, is_maker: bool = False) -> float:
        """Calculate trading fee (entry/exit fee)."""
        if self.use_maker_taker:
            fee_bps = self.maker_fee_bps if is_maker else self.taker_fee_bps
        else:
            fee_bps = self.fee_bps
        return notional * (fee_bps / 10000.0)
    
    def _calculate_funding_fee(self, notional: float, entry_time: pd.Timestamp, exit_time: pd.Timestamp) -> float:
        """
        Calculate funding fee (borrowing cost) for leveraged positions.
        
        Funding fees are charged every 8 hours. For positions held < 24 hours:
        - 0-8 hours: 1 funding period
        - 8-16 hours: 2 funding periods
        - 16-24 hours: 3 funding periods
        
        Args:
            notional: Position notional value
            entry_time: Position entry timestamp
            exit_time: Position exit timestamp
        
        Returns:
            Total funding fee in USD
        """
        if self.leverage <= 1.0:
            return 0.0  # No funding fee without leverage
        
        # Calculate hours held
        time_diff = exit_time - entry_time
        hours_held = time_diff.total_seconds() / 3600.0
        
        # Funding fees are charged every 8 hours
        # Count how many 8-hour periods the position was held
        funding_periods = int(hours_held / 8.0)
        
        # For positions held < 8 hours, still charge 1 period (conservative)
        if funding_periods == 0 and hours_held > 0:
            funding_periods = 1
        
        # Calculate total funding fee
        # Funding fee is applied to notional value (leveraged position size)
        fee_per_period = notional * (self.funding_fee_bps_per_8h / 10000.0)
        total_funding_fee = fee_per_period * funding_periods
        
        return total_funding_fee
    
    def _enter_long(
        self, 
        price: float, 
        timestamp: pd.Timestamp, 
        quantity: Optional[float] = None,
        position_size_usd: Optional[float] = None
    ) -> bool:
        """
        Enter long position.
        
        Args:
            price: Entry price
            timestamp: Entry timestamp
            quantity: Quantity to buy (if None, uses position_size_usd or all capital)
            position_size_usd: Position size in USD (takes precedence over quantity)
        """
        if self.position.side != PositionSide.FLAT:
            return False
        
        # Validate price (must be positive and above minimum threshold to prevent overflow)
        if price <= 1e-10 or not np.isfinite(price):
            return False
        
        # Determine position size
        if position_size_usd is not None:
            # Use specified USD amount
            notional = position_size_usd * self.leverage
            if not np.isfinite(notional) or notional <= 0:
                return False
            quantity = notional / price
        elif quantity is None:
            # Use all available capital with leverage
            available = self.capital * self.leverage
            fee = self._calculate_fee(available)
            notional = available - fee
            if not np.isfinite(notional) or notional <= 0:
                return False
            # Check if division would overflow before computing
            if notional > 1e100 or price < 1e-10:
                return False
            quantity = notional / price
            if not np.isfinite(quantity) or quantity <= 0:
                return False
        else:
            notional = quantity * price
        
        # Apply max position size constraint
        if self.max_position_size is not None:
            max_notional = self.max_position_size * self.leverage
            if notional > max_notional:
                notional = max_notional
                # Use safe division to prevent overflow
                quantity = np.divide(notional, price, out=np.zeros(1), where=price>0)[0]
                if not np.isfinite(quantity) or quantity <= 0:
                    return False
        
        # Validate quantity
        if not np.isfinite(quantity) or quantity <= 0:
            return False
        
        # Check if we have enough capital (considering leverage)
        required_capital = notional / self.leverage
        trading_fee = self._calculate_fee(notional)  # Entry trading fee
        total_cost = required_capital + trading_fee
        
        if total_cost > self.capital or not np.isfinite(total_cost):
            return False
        
        self.position.side = PositionSide.LONG
        self.position.entry_price = price
        self.position.entry_time = timestamp
        self.position.quantity = quantity
        self.position.initial_position_size = notional / self.leverage  # Store base size
        self.position.scale_count = 0
        self.position.stop_loss = None  # Will be set by strategy
        self.position.take_profit = None  # Will be set by strategy
        self.position.trailing_stop = None  # Will be set by strategy
        self.capital -= total_cost  # Pay entry fee and capital requirement
        
        return True
    
    def _enter_short(
        self, 
        price: float, 
        timestamp: pd.Timestamp, 
        quantity: Optional[float] = None,
        position_size_usd: Optional[float] = None
    ) -> bool:
        """
        Enter short position.
        
        Args:
            price: Entry price
            timestamp: Entry timestamp
            quantity: Quantity to short (if None, uses position_size_usd or all capital)
            position_size_usd: Position size in USD (takes precedence over quantity)
        """
        if self.position.side != PositionSide.FLAT:
            return False
        
        # Validate price (must be positive and above minimum threshold to prevent overflow)
        if price <= 1e-10 or not np.isfinite(price):
            return False
        
        # Determine position size
        if position_size_usd is not None:
            # Use specified USD amount
            notional = position_size_usd * self.leverage
            if not np.isfinite(notional) or notional <= 0:
                return False
            quantity = notional / price
        elif quantity is None:
            # Use all available capital with leverage
            available = self.capital * self.leverage
            fee = self._calculate_fee(available)
            notional = available - fee
            if not np.isfinite(notional) or notional <= 0:
                return False
            # Check if division would overflow before computing
            if notional > 1e100 or price < 1e-10:
                return False
            quantity = notional / price
            if not np.isfinite(quantity) or quantity <= 0:
                return False
        else:
            notional = quantity * price
        
        # Apply max position size constraint
        if self.max_position_size is not None:
            max_notional = self.max_position_size * self.leverage
            if notional > max_notional:
                notional = max_notional
                # Use safe division to prevent overflow
                quantity = np.divide(notional, price, out=np.zeros(1), where=price>0)[0]
                if not np.isfinite(quantity) or quantity <= 0:
                    return False
        
        # Validate quantity
        if not np.isfinite(quantity) or quantity <= 0:
            return False
        
        # Check if we have enough capital (considering leverage)
        trading_fee = self._calculate_fee(notional)  # Entry trading fee
        
        if trading_fee > self.capital or not np.isfinite(trading_fee):
            return False
        
        self.position.side = PositionSide.SHORT
        self.position.entry_price = price
        self.position.entry_time = timestamp
        self.position.quantity = quantity
        self.position.initial_position_size = notional / self.leverage  # Store base size
        self.position.scale_count = 0
        self.position.stop_loss = None  # Will be set by strategy
        self.position.take_profit = None  # Will be set by strategy
        self.position.trailing_stop = None  # Will be set by strategy
        self.capital -= trading_fee  # Only pay entry fee (we're borrowing the position)
        
        return True
    
    def _add_to_long(
        self, 
        price: float, 
        quantity: Optional[float] = None,
        scale_multiplier: float = 1.5
    ) -> bool:
        """
        Add to existing long position (scaling in).
        
        Args:
            price: Entry price for additional position
            quantity: Quantity to add (if None, calculates based on scale_multiplier)
            scale_multiplier: Multiplier for position size (1.5 = 50% larger than previous)
        """
        if self.position.side != PositionSide.LONG:
            return False
        
        # Validate price and position values
        if price <= 0 or not np.isfinite(price):
            return False
        if not np.isfinite(self.position.initial_position_size) or self.position.initial_position_size <= 0:
            return False
        
        # Calculate quantity based on scale multiplier if not provided
        if quantity is None:
            # Calculate size: each scale is scale_multiplier times the previous scale size
            # Scale 1: initial_size * scale_multiplier
            # Scale 2: initial_size * scale_multiplier^2
            # etc.
            scale_size_usd = self.position.initial_position_size * (scale_multiplier ** (self.position.scale_count + 1))
            if not np.isfinite(scale_size_usd) or scale_size_usd <= 0:
                return False
            notional = scale_size_usd * self.leverage
            if not np.isfinite(notional) or notional <= 0:
                return False
            quantity = notional / price
        else:
            notional = quantity * price
        
        # Validate quantity
        if not np.isfinite(quantity) or quantity <= 0:
            return False
        
        # Apply max position size constraint
        current_notional = self.position.quantity * price
        if self.max_position_size is not None:
            max_total_notional = self.max_position_size * self.leverage
            if current_notional + notional > max_total_notional:
                max_additional = max_total_notional - current_notional
                if max_additional <= 0 or not np.isfinite(max_additional):
                    return False
                notional = max_additional
                quantity = notional / price
                if not np.isfinite(quantity) or quantity <= 0:
                    return False
        
        # Check capital
        required_capital = notional / self.leverage
        fee = self._calculate_fee(notional)
        total_cost = required_capital + fee
        
        if total_cost > self.capital:
            return False
        
        # Update average entry price (weighted average)
        total_notional = (self.position.quantity * self.position.entry_price) + notional
        total_quantity = self.position.quantity + quantity
        self.position.entry_price = total_notional / total_quantity
        
        self.position.quantity = total_quantity
        self.position.scale_count += 1
        self.capital -= total_cost
        
        return True
    
    def _add_to_short(
        self, 
        price: float, 
        quantity: Optional[float] = None,
        scale_multiplier: float = 1.5
    ) -> bool:
        """
        Add to existing short position (scaling in).
        
        Args:
            price: Entry price for additional position
            quantity: Quantity to add (if None, calculates based on scale_multiplier)
            scale_multiplier: Multiplier for position size (1.5 = 50% larger than previous)
        """
        if self.position.side != PositionSide.SHORT:
            return False
        
        # Validate price and position values
        if price <= 0 or not np.isfinite(price):
            return False
        if not np.isfinite(self.position.initial_position_size) or self.position.initial_position_size <= 0:
            return False
        
        # Calculate quantity based on scale multiplier if not provided
        if quantity is None:
            # Calculate size: each scale is scale_multiplier times the previous scale size
            scale_size_usd = self.position.initial_position_size * (scale_multiplier ** (self.position.scale_count + 1))
            if not np.isfinite(scale_size_usd) or scale_size_usd <= 0:
                return False
            notional = scale_size_usd * self.leverage
            if not np.isfinite(notional) or notional <= 0:
                return False
            quantity = notional / price
        else:
            notional = quantity * price
        
        # Validate quantity
        if not np.isfinite(quantity) or quantity <= 0:
            return False
        
        # Apply max position size constraint
        current_notional = self.position.quantity * price
        if self.max_position_size is not None:
            max_total_notional = self.max_position_size * self.leverage
            if current_notional + notional > max_total_notional:
                max_additional = max_total_notional - current_notional
                if max_additional <= 0 or not np.isfinite(max_additional):
                    return False
                notional = max_additional
                quantity = notional / price
                if not np.isfinite(quantity) or quantity <= 0:
                    return False
        
        # Check capital (shorts only pay fees)
        fee = self._calculate_fee(notional)
        
        if fee > self.capital:
            return False
        
        # Update average entry price (weighted average)
        total_notional = (self.position.quantity * self.position.entry_price) + notional
        total_quantity = self.position.quantity + quantity
        self.position.entry_price = total_notional / total_quantity
        
        self.position.quantity = total_quantity
        self.position.scale_count += 1
        self.capital -= fee  # Only pay fee for shorts
        
        return True
    
    def _exit_position(self, price: float, timestamp: pd.Timestamp, reason: str) -> bool:
        """Exit current position."""
        if self.position.side == PositionSide.FLAT:
            return False
        
        # Validate inputs
        if price <= 0 or not np.isfinite(price):
            return False
        if not np.isfinite(self.position.quantity) or self.position.quantity <= 0:
            return False
        if not np.isfinite(self.position.entry_price) or self.position.entry_price <= 0:
            return False
        
        notional = self.position.quantity * price
        if not np.isfinite(notional):
            return False
        
        # Calculate trading fee (entry/exit)
        trading_fee = self._calculate_fee(notional)
        if not np.isfinite(trading_fee):
            return False
        
        # Calculate funding fee (borrowing cost for leveraged positions)
        funding_fee = self._calculate_funding_fee(
            self.position.quantity * self.position.entry_price,  # Use entry notional
            self.position.entry_time,
            timestamp
        )
        
        total_fee = trading_fee + funding_fee
        
        if self.position.side == PositionSide.LONG:
            # Long exit: sell
            proceeds = notional - trading_fee  # Only trading fee on exit
            if not np.isfinite(proceeds):
                return False
            # Add back the leveraged capital we used
            self.capital += proceeds + (self.position.quantity * self.position.entry_price / self.leverage)
            # Subtract funding fee from capital
            self.capital -= funding_fee
            pnl = proceeds - (self.position.quantity * self.position.entry_price) - funding_fee
        else:  # SHORT
            # Short exit: buy back
            cost = notional + trading_fee  # Only trading fee on exit
            if not np.isfinite(cost):
                return False
            # For shorts, we get back the initial capital we put up
            initial_capital_used = (self.position.quantity * self.position.entry_price) / self.leverage
            self.capital += initial_capital_used - cost
            # Subtract funding fee from capital
            self.capital -= funding_fee
            pnl = (self.position.quantity * self.position.entry_price) - cost - funding_fee
        
        # Validate PnL before calculating percentage
        if not np.isfinite(pnl):
            return False
        
        entry_cost = self.position.quantity * self.position.entry_price
        if entry_cost > 0:
            pnl_pct = (pnl / entry_cost) * 100
        else:
            pnl_pct = 0.0
        
        # Record trade (include both trading and funding fees)
        trade = Trade(
            entry_time=self.position.entry_time,
            exit_time=timestamp,
            side=self.position.side,
            entry_price=self.position.entry_price,
            exit_price=price,
            quantity=self.position.quantity,
            pnl=pnl,
            pnl_pct=pnl_pct,
            fee_paid=total_fee,  # Total fee (trading + funding)
            exit_reason=reason
        )
        self.trades.append(trade)
        
        # Reset position
        self.position = Position()
        
        return True
    
    def _check_limit_fill(self, limit_price: float, order_type: str, high: float, low: float) -> Optional[float]:
        """
        Check if a limit order would fill in this candle.
        Returns fill price if it would fill, None otherwise.
        """
        if order_type == "buy":
            # Buy limit: fills if low <= limit_price
            if low <= limit_price:
                # Fill at limit price or better (use limit_price)
                return limit_price
        else:  # sell/short
            # Sell/short limit: fills if high >= limit_price
            if high >= limit_price:
                # Fill at limit price or better (use limit_price)
                return limit_price
        return None
    
    def _set_stop_loss(self, stop_loss_price: float) -> None:
        """Set fixed stop loss price."""
        if self.position.side == PositionSide.FLAT:
            return
        
        if self.position.side == PositionSide.LONG:
            # Long: stop loss must be below entry price
            if stop_loss_price < self.position.entry_price:
                self.position.stop_loss = stop_loss_price
        else:  # SHORT
            # Short: stop loss must be above entry price
            if stop_loss_price > self.position.entry_price:
                self.position.stop_loss = stop_loss_price
    
    def _set_take_profit(self, take_profit_price: float) -> None:
        """Set fixed take profit price."""
        if self.position.side == PositionSide.FLAT:
            return
        
        if self.position.side == PositionSide.LONG:
            # Long: take profit must be above entry price
            if take_profit_price > self.position.entry_price:
                self.position.take_profit = take_profit_price
        else:  # SHORT
            # Short: take profit must be below entry price
            if take_profit_price < self.position.entry_price:
                self.position.take_profit = take_profit_price
    
    def _update_trailing_stop(
        self,
        close: float,
        atr_value: float,
        atr_mult: float,
        activation_threshold_pct: Optional[float] = None
    ) -> None:
        """Update trailing stop based on ATR."""
        if self.position.side == PositionSide.FLAT:
            return
        
        if self.position.side == PositionSide.LONG:
            # Long trailing stop: trail below price
            new_trail = close - (atr_mult * atr_value)
            
            # Check activation threshold
            if activation_threshold_pct is not None:
                if self.position.trailing_activation_price is None:
                    # Check if we've moved in favor by threshold
                    move_pct = ((close - self.position.entry_price) / self.position.entry_price) * 100
                    if move_pct >= activation_threshold_pct:
                        self.position.trailing_activation_price = close
                        self.position.trailing_stop = new_trail
                else:
                    # Already activated, update trail
                    if self.position.trailing_stop is not None:
                        self.position.trailing_stop = max(self.position.trailing_stop, new_trail)
                    else:
                        self.position.trailing_stop = new_trail
            else:
                # No activation threshold, always trail
                if self.position.trailing_stop is not None:
                    self.position.trailing_stop = max(self.position.trailing_stop, new_trail)
                else:
                    self.position.trailing_stop = new_trail
        
        else:  # SHORT
            # Short trailing stop: trail above price
            new_trail = close + (atr_mult * atr_value)
            
            # Check activation threshold
            if activation_threshold_pct is not None:
                if self.position.trailing_activation_price is None:
                    # Check if we've moved in favor by threshold
                    move_pct = ((self.position.entry_price - close) / self.position.entry_price) * 100
                    if move_pct >= activation_threshold_pct:
                        self.position.trailing_activation_price = close
                        self.position.trailing_stop = new_trail
                else:
                    # Already activated, update trail
                    if self.position.trailing_stop is not None:
                        self.position.trailing_stop = min(self.position.trailing_stop, new_trail)
                    else:
                        self.position.trailing_stop = new_trail
            else:
                # No activation threshold, always trail
                if self.position.trailing_stop is not None:
                    self.position.trailing_stop = min(self.position.trailing_stop, new_trail)
                else:
                    self.position.trailing_stop = new_trail
    
    def _check_liquidation(self, current_price: float) -> bool:
        """
        Check if position should be liquidated due to excessive loss.
        
        For leverage, liquidation typically occurs when:
        - Long: price drops to entry_price * (1 - 1/leverage) = entry_price * (leverage-1)/leverage
        - Short: price rises to entry_price * (1 + 1/leverage) = entry_price * (leverage+1)/leverage
        
        More conservatively, we liquidate when unrealized loss exceeds maintenance margin.
        For 5x leverage, maintenance margin is typically ~20% (1/leverage), so we liquidate at ~80% loss.
        """
        if self.position.side == PositionSide.FLAT:
            return False
        
        if self.leverage <= 1.0:
            return False  # No liquidation risk without leverage
        
        # Calculate liquidation threshold (conservative: 90% of maintenance margin)
        # For 5x leverage: maintenance = 20%, liquidation at ~18% loss
        liquidation_threshold_pct = (1.0 / self.leverage) * 0.9
        
        if self.position.side == PositionSide.LONG:
            # Long liquidation: price drops too much
            loss_pct = (self.position.entry_price - current_price) / self.position.entry_price
            if loss_pct >= liquidation_threshold_pct:
                return True
        else:  # SHORT
            # Short liquidation: price rises too much
            loss_pct = (current_price - self.position.entry_price) / self.position.entry_price
            if loss_pct >= liquidation_threshold_pct:
                return True
        
        return False
    
    def _check_stops(self, high: float, low: float, timestamp: pd.Timestamp) -> Optional[str]:
        """
        Check if stop loss, take profit, or trailing stop would trigger.
        Returns exit reason if triggered, None otherwise.
        
        Priority order:
        1. Liquidation (highest priority)
        2. Stop loss (fixed)
        3. Take profit (fixed)
        4. Trailing stop
        
        Conservative: if both TP and SL could hit in same candle, use worst-case (SL).
        """
        if self.position.side == PositionSide.FLAT:
            return None
        
        # Check liquidation first (highest priority)
        if self._check_liquidation(low if self.position.side == PositionSide.LONG else high):
            return "liquidation"
        
        if self.position.side == PositionSide.LONG:
            # Long position checks
            # Check fixed stop loss first (worst case)
            if self.position.stop_loss is not None and low <= self.position.stop_loss:
                return "stop_loss"
            
            # Check fixed take profit
            if self.position.take_profit is not None and high >= self.position.take_profit:
                return "take_profit"
            
            # Check trailing stop (lowest priority)
            if self.position.trailing_stop is not None and low <= self.position.trailing_stop:
                return "trailing_stop"
        else:  # SHORT
            # Short position checks
            # Check fixed stop loss first (worst case)
            if self.position.stop_loss is not None and high >= self.position.stop_loss:
                return "stop_loss"
            
            # Check fixed take profit
            if self.position.take_profit is not None and low <= self.position.take_profit:
                return "take_profit"
            
            # Check trailing stop (lowest priority)
            if self.position.trailing_stop is not None and high >= self.position.trailing_stop:
                return "trailing_stop"
        
        return None
    
    def run(
        self,
        strategy_func: Callable,
        strategy_params: Dict,
        show_progress: bool = False
    ) -> BacktestResult:
        """
        Run backtest with a strategy function.
        
        Args:
            strategy_func: Function that takes (engine, row, idx, params) and returns signals
            strategy_params: Parameters to pass to strategy function
            show_progress: Whether to show progress bar (requires tqdm)
        """
        self.position = Position()
        self.trades = []
        self.capital = self.initial_capital
        # Pre-allocate equity curve array for better performance
        self.equity_curve = np.zeros(self.n_rows, dtype=np.float64)
        
        # Create a row-like object for strategy functions
        # This maintains compatibility with existing strategy code
        class RowProxy:
            def __init__(self, engine, idx):
                self.engine = engine
                self.idx = idx
                self.name = engine.data_index[idx]
                self._cache = {}
            
            def __getitem__(self, key):
                if key in self._cache:
                    return self._cache[key]
                
                if key == 'open':
                    val = self.engine.data_open[self.idx]
                elif key == 'high':
                    val = self.engine.data_high[self.idx]
                elif key == 'low':
                    val = self.engine.data_low[self.idx]
                elif key == 'close':
                    val = self.engine.data_close[self.idx]
                elif key == 'volume':
                    val = self.engine.data_volume[self.idx]
                elif key in self.engine.data_arrays:
                    val = self.engine.data_arrays[key][self.idx]
                else:
                    # Fallback to DataFrame access (slower)
                    val = self.engine.data_df.iloc[self.idx][key]
                
                self._cache[key] = val
                return val
            
            @property
            def index(self):
                """Return index-like object for column checking (compatibility with pandas Series)."""
                # Capture engine reference for IndexProxy
                engine_ref = self.engine
                
                # Return a set-like object that supports 'in' operator
                class IndexProxy:
                    def __init__(self, engine):
                        self.engine = engine
                    
                    def __contains__(self, key):
                        return (key in ['open', 'high', 'low', 'close', 'volume'] or 
                                key in self.engine.data_arrays or 
                                key in self.engine.data_df.columns)
                    
                    def __iter__(self):
                        # Return iterator over all available columns
                        cols = ['open', 'high', 'low', 'close', 'volume']
                        cols.extend(self.engine.data_arrays.keys())
                        cols.extend(self.engine.data_df.columns)
                        return iter(set(cols))  # Remove duplicates
                
                return IndexProxy(engine_ref)
            
            def __contains__(self, key):
                try:
                    _ = self[key]
                    return True
                except (KeyError, IndexError):
                    return False
            
            def get(self, key, default=None):
                try:
                    return self[key]
                except (KeyError, IndexError):
                    return default
        
        # Progress bar setup
        if show_progress:
            try:
                from tqdm import tqdm
                iterator = tqdm(range(self.n_rows), desc="Backtesting", unit="row")
            except ImportError:
                iterator = range(self.n_rows)
        else:
            iterator = range(self.n_rows)
        
        # Iterate through data using numpy arrays
        for idx in iterator:
            timestamp = self.data_index[idx]
            row = RowProxy(self, idx)
            
            # Update equity curve (accounting for leverage and liquidation)
            current_equity = self.capital
            if self.position.side != PositionSide.FLAT:
                # Check for liquidation first
                if self._check_liquidation(self.data_close[idx]):
                    # Position is liquidated - equity drops to near zero (only remaining capital)
                    current_equity = self.capital * 0.01  # Assume 99% loss on liquidation
                else:
                    # Validate position values
                    if (np.isfinite(self.position.quantity) and self.position.quantity > 0 and
                        np.isfinite(self.position.entry_price) and self.position.entry_price > 0 and
                        np.isfinite(self.data_close[idx]) and self.data_close[idx] > 0):
                        
                        if self.position.side == PositionSide.LONG:
                            # Long: current value of position + remaining capital
                            position_value = self.position.quantity * self.data_close[idx]
                            initial_cost = (self.position.quantity * self.position.entry_price) / self.leverage
                            unrealized_pnl = (position_value - (self.position.quantity * self.position.entry_price)) * self.leverage
                            if np.isfinite(unrealized_pnl) and np.isfinite(initial_cost):
                                current_equity += initial_cost + unrealized_pnl
                        else:  # SHORT
                            # Short: profit/loss from price movement + remaining capital
                            initial_cost = (self.position.quantity * self.position.entry_price) / self.leverage
                            unrealized_pnl = (self.position.quantity * (self.position.entry_price - self.data_close[idx])) * self.leverage
                            if np.isfinite(unrealized_pnl) and np.isfinite(initial_cost):
                                current_equity += initial_cost + unrealized_pnl
            
            # Ensure equity is finite and non-negative
            if np.isfinite(current_equity) and current_equity >= 0:
                self.equity_curve[idx] = current_equity
            else:
                self.equity_curve[idx] = max(0, self.capital)  # Fallback to capital (non-negative)
            
            # Check for exits first (stops, TP, SL, liquidation)
            exit_reason = self._check_stops(self.data_high[idx], self.data_low[idx], timestamp)
            if exit_reason:
                # Determine exit price based on exit reason
                if exit_reason == "liquidation":
                    # Liquidation: use worst price in candle
                    exit_price = self.data_low[idx] if self.position.side == PositionSide.LONG else self.data_high[idx]
                elif exit_reason == "stop_loss" and self.position.stop_loss is not None:
                    exit_price = self.position.stop_loss
                elif exit_reason == "take_profit" and self.position.take_profit is not None:
                    exit_price = self.position.take_profit
                elif exit_reason == "trailing_stop" and self.position.trailing_stop is not None:
                    exit_price = self.position.trailing_stop
                else:
                    exit_price = self.data_close[idx]
                
                self._exit_position(exit_price, timestamp, exit_reason)
                continue
            
            # Call strategy function
            strategy_func(self, row, idx, strategy_params)
        
        # Close any open position at end
        if self.position.side != PositionSide.FLAT:
            last_close = self.data_close[-1]
            last_timestamp = self.data_index[-1]
            self._exit_position(last_close, last_timestamp, "end_of_data")
        
        # Calculate results
        result = BacktestResult()
        result.trades = self.trades
        # Convert numpy array to pandas Series for proper methods
        result.equity_curve = pd.Series(self.equity_curve, index=self.data_index)
        result.total_trades = len(self.trades)
        
        if result.total_trades > 0:
            result.winning_trades = sum(1 for t in self.trades if t.pnl > 0)
            result.losing_trades = sum(1 for t in self.trades if t.pnl <= 0)
            result.win_rate = result.winning_trades / result.total_trades
            
            total_pnl = sum(t.pnl for t in self.trades)
            result.total_return = (self.capital - self.initial_capital) / self.initial_capital * 100
            
            # Calculate max drawdown
            equity_series = result.equity_curve
            running_max = equity_series.expanding().max()
            drawdown = (equity_series - running_max) / running_max * 100
            result.max_drawdown = drawdown.min()
            
            # Sharpe ratio (simplified, using returns)
            if len(equity_series) > 1:
                # Fix FutureWarning: use fill_method=None explicitly
                returns = equity_series.pct_change(fill_method=None).dropna()
                if len(returns) > 0:
                    # Filter out infinite and NaN values
                    returns = returns[np.isfinite(returns)]
                    if len(returns) > 0 and returns.std() > 0:
                        result.sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252 * 24 * 60)  # Annualized
        
        return result


