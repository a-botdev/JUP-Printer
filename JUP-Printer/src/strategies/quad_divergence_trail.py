"""
Quad-stochastic rotation + bullish/bearish divergence confirmation + ATR trailing stop.
"""
from src.backtest.engine import BacktestEngine, PositionSide
from src.features.indicators import find_divergence
import pandas as pd
from typing import Dict


def quad_divergence_trail_strategy(
    engine: BacktestEngine,
    row: pd.Series,
    idx: int,
    params: Dict
) -> None:
    """
    Strategy: Quad-stochastic rotation + divergence confirmation + ATR trailing stop.
    
    Entry conditions:
    - Long: Quad oversold + bullish divergence (price lower low, stoch1 higher low)
    - Short: Quad overbought + bearish divergence (price higher high, stoch1 lower high)
    
    Divergence lookback window for finding extremes.
    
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
    divergence_lookback = params.get('divergence_lookback', 20)
    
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
        return
    
    # Check for divergence - try to use pre-computed divergence signal first
    # Pre-computed divergence uses stoch_k_9, so we check if that matches
    current_divergence = 0
    if stoch_k1 == 9:
        # Try to use pre-computed divergence signal
        divergence_col = f'divergence_{divergence_lookback}_stoch_k_9'
        try:
            current_divergence = row[divergence_col]
            if pd.isna(current_divergence):
                current_divergence = 0
        except (KeyError, IndexError):
            # Fallback: compute on-the-fly (slower)
            if idx >= divergence_lookback:
                price_series = engine.data_df['close'].iloc[idx-divergence_lookback:idx+1]
                stoch1_series = engine.data_df[stoch1_col].iloc[idx-divergence_lookback:idx+1]
                divergence = find_divergence(price_series, stoch1_series, divergence_lookback)
                current_divergence = divergence.iloc[-1] if len(divergence) > 0 else 0
    else:
        # stoch_k1 != 9, need to compute on-the-fly (slower)
        if idx >= divergence_lookback:
            price_series = engine.data_df['close'].iloc[idx-divergence_lookback:idx+1]
            stoch1_series = engine.data_df[stoch1_col].iloc[idx-divergence_lookback:idx+1]
            divergence = find_divergence(price_series, stoch1_series, divergence_lookback)
            current_divergence = divergence.iloc[-1] if len(divergence) > 0 else 0
    
    # Entry signals
    quad_oversold = (stoch1 < oversold and stoch2 < oversold and 
                     stoch3 < oversold and stoch4 < oversold)
    quad_overbought = (stoch1 > overbought and stoch2 > overbought and 
                       stoch3 > overbought and stoch4 > overbought)
    
    # Optional initial position size
    initial_position_size_usd = params.get('initial_position_size_usd', None)
    
    # Enter long: quad oversold + bullish divergence
    if quad_oversold and current_divergence == 1:
        engine._enter_long(
            row['close'], 
            row.name,
            position_size_usd=initial_position_size_usd
        )
        engine._update_trailing_stop(row['close'], atr_value, atr_mult, activation_threshold_pct)
    
    # Enter short: quad overbought + bearish divergence
    elif quad_overbought and current_divergence == -1:
        engine._enter_short(
            row['close'], 
            row.name,
            position_size_usd=initial_position_size_usd
        )
        engine._update_trailing_stop(row['close'], atr_value, atr_mult, activation_threshold_pct)

