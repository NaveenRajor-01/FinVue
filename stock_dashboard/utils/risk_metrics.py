import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def calculate_returns(df: pd.DataFrame) -> pd.Series:
    """
    Calculates the daily returns based on the 'Close' price column.
    """
    if 'Close' not in df.columns:
        logger.warning("Daily returns skipped: 'Close' column missing.")
        return pd.Series(dtype='float64')
        
    try:
        # Calculate daily percentage change, dropping NaN values
        return df['Close'].pct_change().dropna()
    except Exception as e:
        logger.error(f"Error calculating returns: {e}")
        return pd.Series(dtype='float64')

def calculate_risk_metrics(df: pd.DataFrame, risk_free_rate: float = 0.02) -> dict:
    """
    Computes key performance and risk indicators:
    - Annualized Return
    - Annualized Volatility
    - Sharpe Ratio
    - Maximum Drawdown (Value)
    """
    # Initialize default values
    default_metrics = {
        'annualized_return': 0.0,
        'annualized_volatility': 0.0,
        'sharpe_ratio': 0.0,
        'max_drawdown': 0.0
    }
    
    if 'Close' not in df.columns or len(df) < 2:
        return default_metrics
        
    try:
        daily_returns = calculate_returns(df)
        if daily_returns.empty:
            return default_metrics
            
        # Annualized Volatility
        volatility = daily_returns.std() * np.sqrt(252)
        
        # Annualized Return (Geometric/Compound Return)
        # CAGR = (End Value / Start Value) ^ (252 / Trading Days) - 1
        close_prices = df['Close'].dropna()
        trading_days = len(close_prices)
        
        if trading_days > 0 and close_prices.iloc[0] > 0:
            cagr = (close_prices.iloc[-1] / close_prices.iloc[0]) ** (252 / trading_days) - 1
        else:
            cagr = daily_returns.mean() * 252 # Fallback
            
        # Sharpe Ratio
        if volatility > 0:
            sharpe = (cagr - risk_free_rate) / volatility
        else:
            sharpe = 0.0
            
        # Maximum Drawdown calculation
        # Drawdown = (Value / Cumulative Max Value) - 1
        cum_returns = (1 + daily_returns).cumprod()
        running_max = cum_returns.cummax()
        # Avoid division by zero by filling NaNs or replacing zeros
        running_max = np.where(running_max == 0, 1e-8, running_max)
        drawdowns = (cum_returns - running_max) / running_max
        max_dd = drawdowns.min() if len(drawdowns) > 0 else 0.0
        
        return {
            'annualized_return': float(cagr),
            'annualized_volatility': float(volatility),
            'sharpe_ratio': float(sharpe),
            'max_drawdown': float(max_dd)
        }
    except Exception as e:
        logger.error(f"Error calculating risk metrics: {e}")
        return default_metrics

def get_drawdown_series(df: pd.DataFrame) -> pd.Series:
    """
    Computes the running drawdown percentage for each day,
    which is useful for plotting the peak-to-trough losses.
    """
    if 'Close' not in df.columns or len(df) < 2:
        return pd.Series(dtype='float64')
        
    try:
        daily_returns = calculate_returns(df)
        if daily_returns.empty:
            return pd.Series(dtype='float64')
            
        cum_returns = (1 + daily_returns).cumprod()
        running_max = cum_returns.cummax()
        # Ensure division stability
        running_max = np.where(running_max == 0, 1e-8, running_max)
        drawdowns = (cum_returns - running_max) / running_max
        
        # Re-align with the original index (dates) and fill the first NaN
        return pd.Series(drawdowns, index=cum_returns.index) * 100
    except Exception as e:
        logger.error(f"Error computing drawdown series: {e}")
        return pd.Series(dtype='float64')
