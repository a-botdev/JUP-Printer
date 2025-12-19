"""
Quad-stochastic + scaling ladder strategy with limit offsets.
"""
from src.backtest.engine import BacktestEngine, PositionSide
import pandas as pd
from typing import Dict, List


def quad_stoch_scaling_trail_strategy(
    engine: BacktestEngine,
    row: pd.Series,
    idx: int,
    params: Dict
) -> None:
    """
    Strategy: Quad-stochastic extremes entry + scaling ladder + ATR trailing stop.
    
    Entry conditions:
    - Long: stoch1 < OS && stoch2 < OS && stoch3 < OS && stoch4 < OS
    - Short: stoch1 > OB && stoch2 > OB && stoch3 > OB && stoch4 > OB
    
    Scaling ladder:
    - Add to position at predefined levels (1-5 levels)
    - Uses limit orders with offsets
    
    Exit: ATR trailing stop
    """
    # Extract parameters
    stoch_k1 = params.get('stoch_k1', 9)
    stoch_k2 = params.get('stoch_k2', 50)
    stoch_k3 = params.get('stoch_k3', 250)
    stoch_k4 = params.get('stoch_k4', 750)
    oversold = params.get('oversold', 5.0)
    overbought = params.get('overbought', 95.0)
    atr_length = params.get('atr_length', 14)
    atr_mult = params.get('atr_mult', 3.0)
    activation_threshold_pct = params.get('activation_threshold_pct', None)
    
    # Scaling ladder parameters
    scale_levels = params.get('scale_levels', [0.02, 0.04, 0.06, 0.08, 0.10])  # 2%, 4%, 6%, 8%, 10% move against
    initial_limit_offset = params.get('initial_limit_offset', 0.05)  # 0.05%
    scale_limit_offsets = params.get('scale_limit_offsets', [0.10, 0.15, 0.20, 0.25, 0.30])  # 0.1% to 0.3%
    max_scales = params.get('max_scales', 5)
    scale_multiplier = params.get('scale_multiplier', 1.5)  # Each scale is 50% larger (1.5x)
    initial_position_size_usd = params.get('initial_position_size_usd', None)  # Initial position size in USD
    
    # Get indicator values
    stoch1_col = f'stoch_k_{stoch_k1}'
    stoch2_col = f'stoch_k_{stoch_k2}'
    stoch3_col = f'stoch_k_{stoch_k3}'
    stoch4_col = f'stoch_k_{stoch_k4}'
    atr_col = f'atr_{atr_length}'
    
    # Check if indicators are available
    if any(col not in row.index for col in [stoch1_col, stoch2_col, stoch3_col, stoch4_col, atr_col]):
        return
    
    stoch1 = row[stoch1_col]
    stoch2 = row[stoch2_col]
    stoch3 = row[stoch3_col]
    stoch4 = row[stoch4_col]
    atr_value = row[atr_col]
    
    # Skip if any indicator is NaN
    if pd.isna(stoch1) or pd.isna(stoch2) or pd.isna(stoch3) or pd.isna(stoch4) or pd.isna(atr_value):
        return
    
    # Update trailing stop if in position
    if engine.position.side != PositionSide.FLAT:
        engine._update_trailing_stop(
            row['close'],
            atr_value,
            atr_mult,
            activation_threshold_pct
        )
        
        # Check for scaling ladder entries
        # Scale in when price moves against us by the specified percentage thresholds
        current_price = row['close']
        entry_price = engine.position.entry_price
        scale_count = engine.position.scale_count
        
        if engine.position.side == PositionSide.LONG:
            # Check if price moved against us (down) enough to trigger a scale-in
            move_against_pct = ((entry_price - current_price) / entry_price) * 100
            
            # Check if we've hit the next scale level
            if scale_count < max_scales and scale_count < len(scale_levels):
                target_level = scale_levels[scale_count]
                if move_against_pct >= target_level:
                    # Add to position (scale in) - engine will calculate size based on scale_multiplier
                    if engine._add_to_long(current_price, scale_multiplier=scale_multiplier):
                        # Scale count is incremented by engine
                        pass
        
        elif engine.position.side == PositionSide.SHORT:
            # Check if price moved against us (up) enough to trigger a scale-in
            move_against_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Check if we've hit the next scale level
            if scale_count < max_scales and scale_count < len(scale_levels):
                target_level = scale_levels[scale_count]
                if move_against_pct >= target_level:
                    # Add to position (scale in) - engine will calculate size based on scale_multiplier
                    if engine._add_to_short(current_price, scale_multiplier=scale_multiplier):
                        # Scale count is incremented by engine
                        pass
        
        return
    
    # Entry signals
    quad_oversold = (stoch1 < oversold and stoch2 < oversold and 
                     stoch3 < oversold and stoch4 < oversold)
    quad_overbought = (stoch1 > overbought and stoch2 > overbought and 
                       stoch3 > overbought and stoch4 > overbought)
    
    # Enter long on quad oversold
    if quad_oversold:
        engine._enter_long(
            row['close'], 
            row.name,
            position_size_usd=initial_position_size_usd
        )
        # Initialize trailing stop (scale_count initialized by engine)
        engine._update_trailing_stop(row['close'], atr_value, atr_mult, activation_threshold_pct)
    
    # Enter short on quad overbought
    elif quad_overbought:
        engine._enter_short(
            row['close'], 
            row.name,
            position_size_usd=initial_position_size_usd
        )
        # Initialize trailing stop (scale_count initialized by engine)
        engine._update_trailing_stop(row['close'], atr_value, atr_mult, activation_threshold_pct)

