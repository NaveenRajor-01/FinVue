import yfinance as yf
import pandas as pd
import numpy as np
import streamlit as st
import requests
from io import StringIO
import logging

# Set up logging for tracking fetches and errors
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# A pre-defined robust list of global and Indian market tickers for fallback calculations
POPULAR_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX", "AMD", "INTC",
    "JPM", "BAC", "WMT", "DIS", "XOM", "CVX", "TSM", "BABA", "ASML",
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", 
    "BHARTIARTL.NS", "SBIN.NS", "ITC.NS", "HINDUNILVR.NS", "LTIM.NS"
]

def get_stock_info(ticker_symbol: str) -> dict:
    """
    Fetches real-time profile and key performance statistics for a stock.
    Includes comprehensive fallback mechanics if the yfinance info dict is empty or slow.
    """
    symbol = ticker_symbol.upper().strip()
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        # If yfinance returned a valid dictionary, extract fields with safe defaults
        if info and isinstance(info, dict) and len(info) > 1:
            current_price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('ask') or info.get('bid')
            prev_close = info.get('previousClose')
            day_high = info.get('dayHigh') or info.get('regularMarketDayHigh')
            day_low = info.get('dayLow') or info.get('regularMarketDayLow')
            volume = info.get('volume') or info.get('regularMarketVolume')
            
            # If standard price fields are missing, fetch the last 1-day bar
            if current_price is None:
                hist_1d = ticker.history(period="2d")
                if not hist_1d.empty:
                    current_price = hist_1d['Close'].iloc[-1]
                    if len(hist_1d) > 1:
                        prev_close = hist_1d['Close'].iloc[-2]
                    day_high = hist_1d['High'].iloc[-1]
                    day_low = hist_1d['Low'].iloc[-1]
                    volume = hist_1d['Volume'].iloc[-1]
            
            return {
                'symbol': symbol,
                'name': info.get('longName') or info.get('shortName') or symbol,
                'current_price': current_price,
                'previous_close': prev_close,
                'day_high': day_high,
                'day_low': day_low,
                'market_cap': info.get('marketCap'),
                'volume': volume,
                'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                'currency': info.get('currency', 'USD'),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'summary': info.get('longBusinessSummary', 'No description available for this ticker.')
            }
        else:
            # Fallback for when Ticker.info is blocked, empty, or fails (common for non-US markets)
            hist = ticker.history(period="5d")
            if hist.empty:
                raise ValueError("No historical price history available for the ticker.")
            
            current_price = hist['Close'].iloc[-1]
            prev_close = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
            day_high = hist['High'].iloc[-1]
            day_low = hist['Low'].iloc[-1]
            volume = hist['Volume'].iloc[-1]
            
            # Try to fetch 52 week stats from 1 year history
            hist_1y = ticker.history(period="1y")
            fifty_two_high = hist_1y['High'].max() if not hist_1y.empty else None
            fifty_two_low = hist_1y['Low'].min() if not hist_1y.empty else None
            
            return {
                'symbol': symbol,
                'name': symbol,
                'current_price': current_price,
                'previous_close': prev_close,
                'day_high': day_high,
                'day_low': day_low,
                'market_cap': None,  # Information unavailable via simple history
                'volume': volume,
                'fifty_two_week_high': fifty_two_high,
                'fifty_two_week_low': fifty_two_low,
                'currency': 'N/A',
                'sector': 'N/A',
                'industry': 'N/A',
                'summary': 'Full description unavailable (fetched via historical backup).'
            }
    except Exception as e:
        logger.error(f"Error fetching ticker info for {symbol}: {e}")
        return None

@st.cache_data(ttl=3600)  # Cache historical data for 1 hour
def get_historical_data(ticker_symbol: str, start_date, end_date) -> pd.DataFrame:
    """
    Downloads historical stock prices for a specified range.
    Returns a dataframe containing Open, High, Low, Close, Volume, and Date index.
    """
    symbol = ticker_symbol.upper().strip()
    try:
        # Convert date objects to string formatted dates
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        # Download historical values
        df = yf.download(symbol, start=start_str, end=end_str, progress=False)
        
        # Check if downloaded data is empty
        if df.empty:
            return pd.DataFrame()
            
        # Clean multi-index columns if they exist (can occur in newer yfinance versions)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        return df
    except Exception as e:
        logger.error(f"Error fetching historical data for {symbol}: {e}")
        return pd.DataFrame()

def get_comparison_data(tickers: list, start_date, end_date) -> pd.DataFrame:
    """
    Downloads historical close prices for multiple tickers and normalizes their
    performance starting from 0% at the initial start date.
    """
    cleaned_tickers = [t.upper().strip() for t in tickers if t.strip()]
    if not cleaned_tickers:
        return pd.DataFrame()
        
    try:
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        # Download historical data for multiple tickers
        df = yf.download(cleaned_tickers, start=start_str, end=end_str, progress=False)
        
        if df.empty:
            return pd.DataFrame()
            
        # Handle Close column extraction
        if 'Close' in df:
            close_df = df['Close']
        else:
            # If only one ticker is passed, close_df is just that ticker's close
            close_df = df
            
        # Convert close_df to DataFrame if it is a Series
        if isinstance(close_df, pd.Series):
            close_df = pd.DataFrame({cleaned_tickers[0]: close_df})
            
        # Drop rows with all NaN values
        close_df = close_df.dropna(how='all')
        
        # Normalize the data: (Price / First valid price - 1) * 100
        normalized_df = pd.DataFrame(index=close_df.index)
        for ticker in close_df.columns:
            series = close_df[ticker]
            first_valid_idx = series.first_valid_index()
            if first_valid_idx is not None:
                first_price = series.loc[first_valid_idx]
                # Avoid division by zero
                if first_price > 0:
                    normalized_df[ticker] = (series / first_price - 1) * 100
                else:
                    normalized_df[ticker] = np.nan
            else:
                normalized_df[ticker] = np.nan
                
        return normalized_df
    except Exception as e:
        logger.error(f"Error fetching comparison data: {e}")
        return pd.DataFrame()

def _calculate_movers_manually() -> dict:
    """
    Fallback method: downloads the last 2 days of history for POPULAR_TICKERS,
    computes percentage change and daily volume, and returns Sorted Gainers, Losers, and Active.
    """
    logger.info("Executing manual calculations for market movers...")
    try:
        # Download 2 days of closing/volume data for popular tickers
        data = yf.download(POPULAR_TICKERS, period="2d", progress=False)
        
        if data.empty:
            raise ValueError("No fallback data could be retrieved from yfinance.")
            
        # Get levels of columns
        close_df = data['Close'] if 'Close' in data else data
        volume_df = data['Volume'] if 'Volume' in data else pd.DataFrame()
        
        # Ensure dataframes are styled correctly
        if isinstance(close_df, pd.Series):
            return {"gainers": pd.DataFrame(), "losers": pd.DataFrame(), "active": pd.DataFrame()}
            
        # Calculate percent returns: (Last Close - Prev Close) / Prev Close * 100
        returns = {}
        volumes = {}
        last_prices = {}
        
        for ticker in close_df.columns:
            prices = close_df[ticker].dropna()
            vol = volume_df[ticker].dropna() if ticker in volume_df.columns else pd.Series()
            
            if len(prices) >= 2:
                prev_c = prices.iloc[-2]
                last_c = prices.iloc[-1]
                if prev_c > 0:
                    pct = ((last_c - prev_c) / prev_c) * 100
                    returns[ticker] = round(pct, 2)
                    last_prices[ticker] = round(last_c, 2)
                else:
                    returns[ticker] = 0.0
                    last_prices[ticker] = round(last_c, 2)
            elif len(prices) == 1:
                # If only one day available, check change from info (or set to 0.0)
                returns[ticker] = 0.0
                last_prices[ticker] = round(prices.iloc[-1], 2)
            else:
                continue
                
            if not vol.empty:
                volumes[ticker] = int(vol.iloc[-1])
            else:
                volumes[ticker] = 0
                
        # Build master dataframe
        movers_df = pd.DataFrame({
            "Ticker": returns.keys(),
            "Price": [last_prices[t] for t in returns.keys()],
            "Change %": [returns[t] for t in returns.keys()],
            "Volume": [volumes[t] for t in returns.keys()]
        })
        
        # Sort and filter
        gainers = movers_df.sort_values(by="Change %", ascending=False).head(5).copy()
        losers = movers_df.sort_values(by="Change %", ascending=True).head(5).copy()
        active = movers_df.sort_values(by="Volume", ascending=False).head(5).copy()
        
        # Add formatting columns
        for df in [gainers, losers, active]:
            df["Price"] = df["Price"].map(lambda x: f"${x:,.2f}" if x is not None else "N/A")
            df["Volume"] = df["Volume"].map(lambda x: f"{x:,}" if x is not None else "N/A")
            
        return {
            "gainers": gainers.reset_index(drop=True),
            "losers": losers.reset_index(drop=True),
            "active": active.reset_index(drop=True)
        }
    except Exception as e:
        logger.error(f"Failed manual movers calculation: {e}")
        return {
            "gainers": pd.DataFrame(),
            "losers": pd.DataFrame(),
            "active": pd.DataFrame()
        }

@st.cache_data(ttl=1800)  # Cache movers for 30 minutes to reduce scraping hits
def get_market_movers() -> dict:
    """
    Fetches market movers (gainers, losers, active) using a layered strategy:
    1. Try parsing Yahoo Finance web screener pages.
    2. Fall back to manual calculations from POPULAR_TICKERS database.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    movers = {}
    categories = {
        "gainers": "https://finance.yahoo.com/gainers",
        "losers": "https://finance.yahoo.com/losers",
        "active": "https://finance.yahoo.com/most-active"
    }
    
    # Attempt Web Scraping first
    try:
        for cat_name, url in categories.items():
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                # Use StringIO to avoid Pandas read_html deprecation warnings
                dfs = pd.read_html(StringIO(response.text))
                if dfs and len(dfs) > 0:
                    df = dfs[0]
                    # Select and rename core columns
                    # Yahoo tables columns usually are: Symbol, Name, Price (Intraday), Change, % Change, Volume, etc.
                    df_cleaned = df.iloc[:, [0, 2, 4, 5]].copy()
                    df_cleaned.columns = ["Ticker", "Price", "Change %", "Volume"]
                    
                    # Clean percentage changes (e.g. "+3.45%" to float)
                    if df_cleaned["Change %"].dtype == object:
                        df_cleaned["Change %"] = df_cleaned["Change %"].astype(str)\
                            .str.replace('%', '', regex=False)\
                            .str.replace('+', '', regex=False)\
                            .str.replace(',', '', regex=False)\
                            .astype(float)
                            
                    # Take top 5 rows
                    movers[cat_name] = df_cleaned.head(5).reset_index(drop=True)
                else:
                    raise ValueError(f"No tables found on {url}")
            else:
                raise ValueError(f"Request failed with status code {response.status_code}")
                
        # Verify we got all categories
        if len(movers) == 3:
            logger.info("Successfully scraped market movers from Yahoo Finance.")
            return movers
            
    except Exception as e:
        logger.warning(f"Yahoo Finance movers scraping failed ({e}). Reverting to yfinance dynamic computations.")
        
    # If scraping failed, fall back to calculation
    return _calculate_movers_manually()
