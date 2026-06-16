import pandas as pd
import ta
import logging

logger = logging.getLogger(__name__)

def add_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds 20-day, 50-day, and 200-day Simple Moving Averages (SMA) to the DataFrame.
    """
    df = df.copy()
    if 'Close' not in df.columns:
        logger.warning("Moving Averages calculation skipped: 'Close' column missing.")
        return df
        
    try:
        # Convert Close column to float series to ensure compatibility
        close_series = df['Close'].astype(float)
        
        # Calculate 20-Day SMA
        df['SMA_20'] = ta.trend.sma_indicator(close_series, window=20)
        # Calculate 50-Day SMA
        df['SMA_50'] = ta.trend.sma_indicator(close_series, window=50)
        # Calculate 200-Day SMA
        df['SMA_200'] = ta.trend.sma_indicator(close_series, window=200)
    except Exception as e:
        logger.error(f"Error calculating Moving Averages: {e}")
        df['SMA_20'] = None
        df['SMA_50'] = None
        df['SMA_200'] = None
        
    return df

def add_rsi(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    """
    Adds the Relative Strength Index (RSI) indicator to the DataFrame.
    """
    df = df.copy()
    if 'Close' not in df.columns:
        logger.warning("RSI calculation skipped: 'Close' column missing.")
        return df
        
    try:
        close_series = df['Close'].astype(float)
        # Calculate RSI
        df['RSI'] = ta.momentum.rsi(close_series, window=window)
    except Exception as e:
        logger.error(f"Error calculating RSI: {e}")
        df['RSI'] = None
        
    return df

def add_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """
    Adds Moving Average Convergence Divergence (MACD) line, signal, and histogram (diff) to the DataFrame.
    """
    df = df.copy()
    if 'Close' not in df.columns:
        logger.warning("MACD calculation skipped: 'Close' column missing.")
        return df
        
    try:
        close_series = df['Close'].astype(float)
        # MACD Line
        df['MACD'] = ta.trend.macd(close_series, window_fast=fast, window_slow=slow)
        # Signal Line
        df['MACD_Signal'] = ta.trend.macd_signal(close_series, window_fast=fast, window_slow=slow, window_sign=signal)
        # Histogram
        df['MACD_Diff'] = ta.trend.macd_diff(close_series, window_fast=fast, window_slow=slow, window_sign=signal)
    except Exception as e:
        logger.error(f"Error calculating MACD: {e}")
        df['MACD'] = None
        df['MACD_Signal'] = None
        df['MACD_Diff'] = None
        
    return df

def add_bollinger_bands(df: pd.DataFrame, window: int = 20, window_dev: int = 2) -> pd.DataFrame:
    """
    Adds Bollinger Bands (High Band, Low Band, Middle Band/MA) to the DataFrame.
    """
    df = df.copy()
    if 'Close' not in df.columns:
        logger.warning("Bollinger Bands calculation skipped: 'Close' column missing.")
        return df
        
    try:
        close_series = df['Close'].astype(float)
        # Bollinger Bands High Band
        df['BB_High'] = ta.volatility.bollinger_hband(close_series, window=window, window_dev=window_dev)
        # Bollinger Bands Low Band
        df['BB_Low'] = ta.volatility.bollinger_lband(close_series, window=window, window_dev=window_dev)
        # Bollinger Bands Middle Band (Simple Moving Average)
        df['BB_Middle'] = ta.volatility.bollinger_mavg(close_series, window=window)
    except Exception as e:
        logger.error(f"Error calculating Bollinger Bands: {e}")
        df['BB_High'] = None
        df['BB_Low'] = None
        df['BB_Middle'] = None
        
    return df
