import streamlit as st
import pandas as pd
import numpy as np
import datetime
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Import local modules containing utility functions
import utils.data_fetcher as df_fetcher
import utils.indicators as ind
import utils.risk_metrics as risk

# Set up page configurations for a wide financial screen
st.set_page_config(
    page_title="FinVue | Stock Price Tracking & Analysis Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling via CSS to give a modern, glassmorphic financial terminal feel
st.markdown("""
<style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;600;700&display=swap');
    
    /* Global Styles */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Header/Title Styles */
    .title-container {
        display: flex;
        align-items: center;
        margin-bottom: 25px;
        padding-bottom: 15px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.1);
    }
    .main-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #00C6FF, #0072FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .subtitle {
        color: #A0A5B5;
        font-size: 1rem;
        margin-top: 5px;
    }
    
    /* Glassmorphic Metric Cards */
    .metric-card {
        background: rgba(30, 34, 42, 0.65);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.15);
        transition: transform 0.2s ease, border-color 0.2s ease;
        margin-bottom: 15px;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(0, 198, 255, 0.4);
    }
    .metric-label {
        font-size: 0.8rem;
        color: #A0A5B5;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .metric-value {
        font-family: 'Outfit', sans-serif;
        font-size: 1.8rem;
        font-weight: 600;
        color: #FFFFFF;
        margin-top: 8px;
    }
    .metric-change {
        font-size: 0.9rem;
        font-weight: 600;
        margin-top: 6px;
        display: flex;
        align-items: center;
    }
    .positive {
        color: #00E676;
    }
    .negative {
        color: #FF1744;
    }
    .neutral {
        color: #B0BEC5;
    }
    
    /* Company Profile Styles */
    .profile-card {
        background: rgba(22, 28, 36, 0.7);
        border-left: 5px solid #0072FF;
        border-radius: 4px 12px 12px 4px;
        padding: 20px;
        margin-bottom: 25px;
        border-top: 1px solid rgba(255, 255, 255, 0.05);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
        border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    }
    .profile-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.4rem;
        font-weight: 600;
        color: #FFFFFF;
        margin-bottom: 10px;
    }
    .profile-desc {
        color: #E2E8F0;
        font-size: 0.95rem;
        line-height: 1.6;
        text-align: justify;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to format large financial stats (e.g. Market Cap)
def format_large_number(num, currency="USD"):
    prefix = f"{currency} " if currency != "USD" else "$"
    if num is None:
        return "N/A"
    try:
        num = float(num)
        if num >= 1e12:
            return f"{prefix}{num/1e12:.2f}T"
        elif num >= 1e9:
            return f"{prefix}{num/1e9:.2f}B"
        elif num >= 1e6:
            return f"{prefix}{num/1e6:.2f}M"
        else:
            return f"{prefix}{num:,.2f}"
    except Exception:
        return "N/A"

# Helper function to render a custom HTML metric card
def render_kpi_card(label, value, change=None, is_positive=None, suffix=""):
    change_html = ""
    if change is not None:
        color_class = "positive" if is_positive else "negative" if is_positive is not None else "neutral"
        symbol = "+" if (is_positive and not str(change).startswith("+") and not str(change).startswith("-")) else ""
        change_html = f"<div class='metric-change {color_class}'>{symbol}{change}{suffix}</div>"
        
    card_html = f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {change_html}
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

# Helper function to apply our uniform dark layout theme to Plotly charts
def apply_plotly_theme(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_family="Inter",
        font_color="#E2E8F0",
        margin=dict(l=40, r=40, t=40, b=40),
        xaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            linecolor="rgba(255,255,255,0.1)",
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            linecolor="rgba(255,255,255,0.1)",
        )
    )
    return fig

# Setup the side navigation panel
st.sidebar.markdown("<h2 style='font-family: Outfit; font-weight: 700; color: #00C6FF;'>FinVue Dashboard</h2>", unsafe_allow_html=True)

# Input field for searching a stock ticker
ticker_input = st.sidebar.text_input("Stock Ticker Symbol", value="AAPL", help="Enter standard tickers (e.g. AAPL, TSLA) or Indian stock tickers (e.g. RELIANCE.NS, TCS.NS)").upper().strip()

# Date selection pickers
today = datetime.date.today()
one_year_ago = today - datetime.timedelta(days=365)
start_date = st.sidebar.date_input("Start Date", value=one_year_ago, max_value=today)
end_date = st.sidebar.date_input("End Date", value=today, min_value=start_date, max_value=today)

# Navigation Menu
nav_selection = st.sidebar.radio(
    "Navigation",
    options=[
        "📈 Market Overview",
        "📊 Technical Indicators",
        "⚖️ Stock Comparison",
        "⚠️ Risk Analysis",
        "🔥 Market Movers",
        "📥 Download Center"
    ]
)

# Render main logo and current status bar
st.markdown(f"""
<div class="title-container">
    <div>
        <h1 class="main-title">FinVue Financial Terminal</h1>
        <div class="subtitle">Real-Time Tracker, Multi-Stock Compare, Risk & Technical Indicators Panel</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Load basic ticker information
if not ticker_input:
    st.warning("Please enter a stock ticker in the sidebar to begin.")
else:
    with st.spinner("Fetching real-time market profile..."):
        info = df_fetcher.get_stock_info(ticker_input)
        
    if info is None:
        st.error(f"⚠️ Error: The ticker '{ticker_input}' could not be resolved. Please verify the symbol is correct on Yahoo Finance.")
    else:
        # Load historical prices for the selected dates
        with st.spinner("Downloading historical price records..."):
            hist_data = df_fetcher.get_historical_data(ticker_input, start_date, end_date)

        # -------------------------------------------------------------
        # NAVIGATION PAGE 1: MARKET OVERVIEW
        # -------------------------------------------------------------
        if nav_selection == "📈 Market Overview":
            # 1. Company Profile Header
            st.markdown(f"""
            <div class="profile-card">
                <div class="profile-title">{info['name']} ({info['symbol']}) — {info['sector']} | {info['industry']}</div>
                <div class="profile-desc">{info['summary']}</div>
            </div>
            """, unsafe_allow_html=True)
            
            # 2. KPI Metric Cards
            col1, col2, col3, col4 = st.columns(4)
            
            # Column 1: Current Price & Day Change
            current_price = info['current_price']
            prev_close = info['previous_close']
            currency = info['currency']
            curr_symbol = f"{currency} " if currency != "USD" else "$"
            
            if current_price is not None and prev_close is not None:
                day_change = current_price - prev_close
                day_pct = (day_change / prev_close) * 100
                is_pos = day_change >= 0
                change_str = f"{curr_symbol}{day_change:+.2f} ({day_pct:+.2f}%)"
                val_str = f"{curr_symbol}{current_price:,.2f}"
            else:
                val_str = f"{curr_symbol}{current_price:,.2f}" if current_price is not None else "N/A"
                change_str = None
                is_pos = None
                
            with col1:
                render_kpi_card("Current Price", val_str, change_str, is_pos)
                
            # Column 2: Day High & Low Range
            day_range = "N/A"
            if info['day_high'] is not None and info['day_low'] is not None:
                day_range = f"{curr_symbol}{info['day_low']:,.2f} - {curr_symbol}{info['day_high']:,.2f}"
            with col2:
                render_kpi_card("Day range (Low - High)", day_range)
                
            # Column 3: 52-Week Range
            range_52w = "N/A"
            if info['fifty_two_week_low'] is not None and info['fifty_two_week_high'] is not None:
                range_52w = f"{curr_symbol}{info['fifty_two_week_low']:,.2f} - {curr_symbol}{info['fifty_two_week_high']:,.2f}"
            with col3:
                render_kpi_card("52-Week Range", range_52w)
                
            # Column 4: Market Cap
            cap_str = format_large_number(info['market_cap'], currency=currency)
            with col4:
                render_kpi_card("Market Capitalization", cap_str)
                
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Check if historical data is empty
            if hist_data.empty:
                st.warning(f"No historical price records found for {ticker_input} between {start_date} and {end_date}.")
            else:
                # 3. Interactive Charts Tab Layout
                chart_tab1, chart_tab2, chart_tab3, chart_tab4 = st.tabs([
                    "📈 Close Price History", 
                    "🕯️ Candlestick Chart", 
                    "📊 Trading Volume", 
                    "🔄 Daily Returns Timeline"
                ])
                
                with chart_tab1:
                    fig_line = go.Figure()
                    fig_line.add_trace(go.Scatter(
                        x=hist_data.index, 
                        y=hist_data['Close'], 
                        mode='lines', 
                        line=dict(color='#00C6FF', width=2),
                        name="Close Price"
                    ))
                    fig_line.update_layout(
                        title=f"{info['name']} ({info['symbol']}) Close Price History",
                        xaxis_title="Date",
                        yaxis_title=f"Price ({currency})"
                    )
                    st.plotly_chart(apply_plotly_theme(fig_line), use_container_width=True)
                    
                with chart_tab2:
                    fig_candle = go.Figure()
                    fig_candle.add_trace(go.Candlestick(
                        x=hist_data.index,
                        open=hist_data['Open'],
                        high=hist_data['High'],
                        low=hist_data['Low'],
                        close=hist_data['Close'],
                        name="OHLC Bars"
                    ))
                    fig_candle.update_layout(
                        title=f"{info['name']} ({info['symbol']}) Candlestick Visualizer",
                        xaxis_title="Date",
                        yaxis_title=f"Price ({currency})"
                    )
                    st.plotly_chart(apply_plotly_theme(fig_candle), use_container_width=True)
                    
                with chart_tab3:
                    fig_vol = go.Figure()
                    fig_vol.add_trace(go.Bar(
                        x=hist_data.index,
                        y=hist_data['Volume'],
                        marker_color='#0072FF',
                        name="Volume"
                    ))
                    fig_vol.update_layout(
                        title=f"{info['name']} ({info['symbol']}) Daily Trading Volume",
                        xaxis_title="Date",
                        yaxis_title="Volume"
                    )
                    st.plotly_chart(apply_plotly_theme(fig_vol), use_container_width=True)
                    
                with chart_tab4:
                    daily_rets = risk.calculate_returns(hist_data)
                    if not daily_rets.empty:
                        fig_ret = go.Figure()
                        fig_ret.add_trace(go.Scatter(
                            x=daily_rets.index,
                            y=daily_rets * 100,
                            mode='lines',
                            line=dict(color='#00E676', width=1.5),
                            name="Daily Return %"
                        ))
                        fig_ret.update_layout(
                            title="Daily Percentage Returns over Time",
                            xaxis_title="Date",
                            yaxis_title="Return (%)"
                        )
                        st.plotly_chart(apply_plotly_theme(fig_ret), use_container_width=True)
                    else:
                        st.info("Insufficient history to compute daily returns.")

        # -------------------------------------------------------------
        # NAVIGATION PAGE 2: TECHNICAL INDICATORS
        # -------------------------------------------------------------
        elif nav_selection == "📊 Technical Indicators":
            if hist_data.empty:
                st.warning(f"No price records found to analyze for {ticker_input}.")
            else:
                # Sidebar overlay selectors (rendered contextually in sidebar when this page is open)
                st.sidebar.markdown("---")
                st.sidebar.subheader("Chart Overlays")
                show_sma20 = st.sidebar.checkbox("20-Day SMA", value=True)
                show_sma50 = st.sidebar.checkbox("50-Day SMA", value=False)
                show_sma200 = st.sidebar.checkbox("200-Day SMA", value=False)
                show_bb = st.sidebar.checkbox("Bollinger Bands", value=True)
                
                # Fetch computed technical indicators
                df_with_inds = ind.add_moving_averages(hist_data)
                df_with_inds = ind.add_rsi(df_with_inds)
                df_with_inds = ind.add_macd(df_with_inds)
                df_with_inds = ind.add_bollinger_bands(df_with_inds)
                
                st.subheader(f"Technical Analysis Panels — {info['name']}")
                
                # Primary Overlaid Candlestick/Line Price Chart
                fig_primary = go.Figure()
                
                # Main Candlestick series
                fig_primary.add_trace(go.Candlestick(
                    x=df_with_inds.index,
                    open=df_with_inds['Open'],
                    high=df_with_inds['High'],
                    low=df_with_inds['Low'],
                    close=df_with_inds['Close'],
                    name="Candlestick",
                    opacity=0.85
                ))
                
                # Overlay SMA Lines
                if show_sma20:
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['SMA_20'],
                        mode='lines', line=dict(color='#FFA000', width=1.5), name='SMA 20'
                    ))
                if show_sma50:
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['SMA_50'],
                        mode='lines', line=dict(color='#E040FB', width=1.5), name='SMA 50'
                    ))
                if show_sma200:
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['SMA_200'],
                        mode='lines', line=dict(color='#00E676', width=1.5), name='SMA 200'
                    ))
                    
                # Overlay Bollinger Bands
                if show_bb:
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['BB_High'],
                        mode='lines', line=dict(color='rgba(0, 198, 255, 0.4)', width=1, dash='dash'),
                        name='Bollinger High'
                    ))
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['BB_Low'],
                        mode='lines', line=dict(color='rgba(0, 198, 255, 0.4)', width=1, dash='dash'),
                        name='Bollinger Low',
                        fill='tonexty', fillcolor='rgba(0, 198, 255, 0.03)'
                    ))
                    fig_primary.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['BB_Middle'],
                        mode='lines', line=dict(color='#00C6FF', width=1), name='Bollinger Middle'
                    ))
                    
                fig_primary.update_layout(
                    title=f"Price Charts & Overlays ({info['currency']})",
                    xaxis_title="Date",
                    yaxis_title="Price",
                    height=550
                )
                st.plotly_chart(apply_plotly_theme(fig_primary), use_container_width=True)
                
                # Second Row: Indicators Split
                ind_col1, ind_col2 = st.columns(2)
                
                # RSI Panel
                with ind_col1:
                    fig_rsi = go.Figure()
                    fig_rsi.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['RSI'],
                        mode='lines', line=dict(color='#FFD54F', width=2), name="RSI (14)"
                    ))
                    
                    # Highlight overbought and oversold thresholds
                    fig_rsi.add_hline(y=70, line_dash="dash", line_color="#FF1744", line_width=1.5)
                    fig_rsi.add_hline(y=30, line_dash="dash", line_color="#00E676", line_width=1.5)
                    
                    # Highlight the neutral mid-point 50
                    fig_rsi.add_hline(y=50, line_dash="dot", line_color="rgba(255,255,255,0.3)", line_width=1)
                    
                    fig_rsi.update_layout(
                        title="Relative Strength Index (RSI-14)",
                        xaxis_title="Date",
                        yaxis_title="RSI Value",
                        yaxis=dict(range=[0, 100]),
                        height=350
                    )
                    st.plotly_chart(apply_plotly_theme(fig_rsi), use_container_width=True)
                    
                # MACD Panel
                with ind_col2:
                    fig_macd = go.Figure()
                    # MACD line
                    fig_macd.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['MACD'],
                        mode='lines', line=dict(color='#2979FF', width=1.5), name="MACD"
                    ))
                    # Signal line
                    fig_macd.add_trace(go.Scatter(
                        x=df_with_inds.index, y=df_with_inds['MACD_Signal'],
                        mode='lines', line=dict(color='#FF9100', width=1.5), name="Signal"
                    ))
                    # Histogram bars
                    fig_macd.add_trace(go.Bar(
                        x=df_with_inds.index, y=df_with_inds['MACD_Diff'],
                        marker_color=np.where(df_with_inds['MACD_Diff'] >= 0, '#00E676', '#FF1744'),
                        name="Histogram"
                    ))
                    
                    fig_macd.update_layout(
                        title="Moving Average Convergence Divergence (MACD)",
                        xaxis_title="Date",
                        yaxis_title="MACD Value",
                        height=350
                    )
                    st.plotly_chart(apply_plotly_theme(fig_macd), use_container_width=True)

        # -------------------------------------------------------------
        # NAVIGATION PAGE 3: STOCK COMPARISON MODULE
        # -------------------------------------------------------------
        elif nav_selection == "⚖️ Stock Comparison":
            st.subheader("Multi-Stock Comparative Analysis")
            
            # Select comparison tickers (defaults include the searched ticker)
            default_comparisons = list(set([ticker_input, "AAPL", "MSFT", "TSLA", "GOOGL"]))
            compare_list = st.multiselect(
                "Select Ticker Symbols to Compare",
                options=df_fetcher.POPULAR_TICKERS + [ticker_input],
                default=default_comparisons
            )
            
            if len(compare_list) < 2:
                st.warning("Please choose at least 2 tickers to compare performance.")
            else:
                with st.spinner("Downloading comparative history..."):
                    normalized_data = df_fetcher.get_comparison_data(compare_list, start_date, end_date)
                    
                if normalized_data.empty:
                    st.error("No historical records available for the selected comparative set.")
                else:
                    # Normalized Growth Chart
                    fig_comp = go.Figure()
                    for ticker in normalized_data.columns:
                        fig_comp.add_trace(go.Scatter(
                            x=normalized_data.index,
                            y=normalized_data[ticker],
                            mode='lines',
                            name=ticker,
                            line=dict(width=2)
                        ))
                    fig_comp.update_layout(
                        title=f"Normalized Growth Over Selection Range (Base: 0% at {start_date.strftime('%Y-%m-%d')})",
                        xaxis_title="Date",
                        yaxis_title="Performance (%)"
                    )
                    st.plotly_chart(apply_plotly_theme(fig_comp), use_container_width=True)
                    
                    # Create detailed metrics comparisons
                    metrics_rows = []
                    for ticker in compare_list:
                        tick_data = df_fetcher.get_historical_data(ticker, start_date, end_date)
                        if not tick_data.empty:
                            m = risk.calculate_risk_metrics(tick_data)
                            close_col = tick_data['Close'].dropna()
                            if len(close_col) >= 2:
                                start_val = close_col.iloc[0]
                                end_val = close_col.iloc[-1]
                                total_ret = ((end_val - start_val) / start_val) * 100
                            else:
                                start_val, end_val, total_ret = 0, 0, 0
                                
                            metrics_rows.append({
                                "Ticker": ticker,
                                "Start Price": f"${start_val:,.2f}" if start_val > 0 else "N/A",
                                "End Price": f"${end_val:,.2f}" if end_val > 0 else "N/A",
                                "Total Return %": round(total_ret, 2),
                                "Annualized CAGR %": round(m['annualized_return'] * 100, 2),
                                "Volatility (Annual) %": round(m['annualized_volatility'] * 100, 2),
                                "Sharpe Ratio": round(m['sharpe_ratio'], 2)
                            })
                            
                    comp_df = pd.DataFrame(metrics_rows)
                    st.markdown("### Comparative Performance Ledger")
                    st.dataframe(comp_df, use_container_width=True)
                    
                    # KPI Summary comparison
                    st.markdown("### Top Growth Performer")
                    best_performer = comp_df.sort_values(by="Total Return %", ascending=False).iloc[0]
                    render_kpi_card(
                        label=f"Top Performer: {best_performer['Ticker']}",
                        value=f"{best_performer['Total Return %']:+.2f}% Total Return",
                        change=f"CAGR: {best_performer['Annualized CAGR %']}% | Sharpe Ratio: {best_performer['Sharpe Ratio']}",
                        is_positive=best_performer['Total Return %'] >= 0
                    )

        # -------------------------------------------------------------
        # NAVIGATION PAGE 4: RISK ANALYSIS
        # -------------------------------------------------------------
        elif nav_selection == "⚠️ Risk Analysis":
            if hist_data.empty:
                st.warning("No price history available to parse portfolio risks.")
            else:
                st.subheader(f"Risk and Performance Profile — {info['name']}")
                
                # Interactive risk-free rate slider
                rf_slider = st.sidebar.slider(
                    "Risk-Free Rate (Annualized)", 
                    min_value=0.0, max_value=0.10, value=0.02, step=0.005,
                    format="%.3f"
                )
                
                # Calculations
                daily_returns = risk.calculate_returns(hist_data)
                risk_metrics = risk.calculate_risk_metrics(hist_data, risk_free_rate=rf_slider)
                drawdown_series = risk.get_drawdown_series(hist_data)
                
                # Row 1: KPI Metric Cards
                risk_col1, risk_col2, risk_col3, risk_col4 = st.columns(4)
                
                with risk_col1:
                    render_kpi_card(
                        "Annual CAGR", 
                        f"{risk_metrics['annualized_return']*100:.2f}%",
                        change="Compound Annual Growth Rate", is_positive=risk_metrics['annualized_return'] >= 0
                    )
                with risk_col2:
                    render_kpi_card(
                        "Annual Volatility", 
                        f"{risk_metrics['annualized_volatility']*100:.2f}%",
                        change="Return Std Dev (Annualized)", is_positive=False if risk_metrics['annualized_volatility'] > 0.35 else None
                    )
                with risk_col3:
                    render_kpi_card(
                        "Sharpe Ratio", 
                        f"{risk_metrics['sharpe_ratio']:.2f}",
                        change="Excess return per unit risk", is_positive=risk_metrics['sharpe_ratio'] > 1.0
                    )
                with risk_col4:
                    render_kpi_card(
                        "Maximum Drawdown", 
                        f"{risk_metrics['max_drawdown']*100:.2f}%",
                        change="Peak-to-Trough drop", is_positive=False
                    )
                    
                st.markdown("<br>", unsafe_allow_html=True)
                
                # Row 2: Charts Panel
                chart_risk1, chart_risk2 = st.columns(2)
                
                # Returns Distribution Histogram
                with chart_risk1:
                    if not daily_returns.empty:
                        fig_hist = go.Figure()
                        # Add raw returns
                        fig_hist.add_trace(go.Histogram(
                            x=daily_returns * 100,
                            nbinsx=50,
                            marker_color='#00C6FF',
                            opacity=0.75,
                            name="Returns Dist"
                        ))
                        
                        # Mark average and standard deviations
                        mean_ret = daily_returns.mean() * 100
                        std_ret = daily_returns.std() * 100
                        
                        fig_hist.add_vline(x=mean_ret, line_dash="dash", line_color="#FFFFFF", line_width=2, annotation_text="Mean")
                        fig_hist.add_vline(x=mean_ret + std_ret, line_dash="dot", line_color="#FF9100", annotation_text="+1 SD")
                        fig_hist.add_vline(x=mean_ret - std_ret, line_dash="dot", line_color="#FF9100", annotation_text="-1 SD")
                        
                        fig_hist.update_layout(
                            title="Daily Returns Frequency Distribution (%)",
                            xaxis_title="Daily Return (%)",
                            yaxis_title="Frequency Count"
                        )
                        st.plotly_chart(apply_plotly_theme(fig_hist), use_container_width=True)
                    else:
                        st.info("Insufficient return history for histogram distribution.")
                        
                # Running Peak-to-Trough Drawdown
                with chart_risk2:
                    if not drawdown_series.empty:
                        fig_dd = go.Figure()
                        fig_dd.add_trace(go.Scatter(
                            x=drawdown_series.index,
                            y=drawdown_series,
                            mode='lines',
                            line=dict(color='#FF1744', width=1.5),
                            fill='tozeroy',
                            fillcolor='rgba(255, 23, 68, 0.05)',
                            name="Drawdown"
                        ))
                        fig_dd.update_layout(
                            title="Running Equity Drawdown timeline (%)",
                            xaxis_title="Date",
                            yaxis_title="Drawdown (%)",
                            yaxis=dict(range=[drawdown_series.min() - 2, 0])
                        )
                        st.plotly_chart(apply_plotly_theme(fig_dd), use_container_width=True)
                    else:
                        st.info("Insufficient drawdown history to compile a timeline.")

        # -------------------------------------------------------------
        # NAVIGATION PAGE 5: MARKET MOVERS
        # -------------------------------------------------------------
        elif nav_selection == "🔥 Market Movers":
            st.subheader("Market Movers & Highlighted Tickers")
            
            with st.spinner("Compiling active movers lists..."):
                movers_dict = df_fetcher.get_market_movers()
                
            col_mv1, col_mv2, col_mv3 = st.columns(3)
            
            # Column 1: Top Gainers
            with col_mv1:
                st.markdown("<h4 style='color: #00E676; font-family: Outfit; font-weight: 600;'>🚀 Top Gainers</h4>", unsafe_allow_html=True)
                df_g = movers_dict.get('gainers', pd.DataFrame())
                if not df_g.empty:
                    # Stylized tables
                    st.dataframe(df_g, use_container_width=True, hide_index=True)
                else:
                    st.info("Top gainers currently unavailable.")
                    
            # Column 2: Top Losers
            with col_mv2:
                st.markdown("<h4 style='color: #FF1744; font-family: Outfit; font-weight: 600;'>📉 Top Losers</h4>", unsafe_allow_html=True)
                df_l = movers_dict.get('losers', pd.DataFrame())
                if not df_l.empty:
                    st.dataframe(df_l, use_container_width=True, hide_index=True)
                else:
                    st.info("Top losers currently unavailable.")
                    
            # Column 3: Most Active by Volume
            with col_mv3:
                st.markdown("<h4 style='color: #00C6FF; font-family: Outfit; font-weight: 600;'>🔊 Most Active</h4>", unsafe_allow_html=True)
                df_a = movers_dict.get('active', pd.DataFrame())
                if not df_a.empty:
                    st.dataframe(df_a, use_container_width=True, hide_index=True)
                else:
                    st.info("Most active stats currently unavailable.")
            
            # Show fallback note if relevant
            # Fallback data has columns like 'Price', 'Change %', 'Volume' with strings instead of scraped raw types
            st.info("💡 Data list generated from active global/local indices. Changes calculations represent day-over-day shifts in market closings.")

        # -------------------------------------------------------------
        # NAVIGATION PAGE 6: DOWNLOAD CENTER
        # -------------------------------------------------------------
        elif nav_selection == "📥 Download Center":
            st.subheader("Data Export Hub")
            
            if hist_data.empty:
                st.warning("No data loaded. Please make sure ticker is correctly fetched.")
            else:
                # Compile complete dataset with indicators for download
                df_indicators = ind.add_moving_averages(hist_data)
                df_indicators = ind.add_rsi(df_indicators)
                df_indicators = ind.add_macd(df_indicators)
                df_indicators = ind.add_bollinger_bands(df_indicators)
                
                # Compile Risk Metrics summary
                risk_summary = risk.calculate_risk_metrics(hist_data)
                risk_df = pd.DataFrame(list(risk_summary.items()), columns=['Risk Parameter', 'Value'])
                
                col_exp1, col_exp2 = st.columns(2)
                
                with col_exp1:
                    st.markdown("### Export Raw CSV Summaries")
                    
                    # CSV 1: Hist Price
                    csv_hist = hist_data.to_csv().encode('utf-8')
                    st.download_button(
                        label="📥 Download Historical Prices (CSV)",
                        data=csv_hist,
                        file_name=f"{ticker_input}_historical_prices.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                    
                    # CSV 2: Indicators
                    csv_ind = df_indicators.to_csv().encode('utf-8')
                    st.download_button(
                        label="📥 Download Technical Indicators (CSV)",
                        data=csv_ind,
                        file_name=f"{ticker_input}_technical_indicators.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                    
                    # CSV 3: Risk Metrics
                    csv_risk = risk_df.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="📥 Download Risk Summary (CSV)",
                        data=csv_risk,
                        file_name=f"{ticker_input}_risk_summary.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                    
                with col_exp2:
                    st.markdown("### Professional Excel Report")
                    st.write(
                        "Click below to generate a multi-sheet, premium-styled Excel report containing "
                        "Overview statistics, raw Historical Price points, Technical Indicators, and Risk Metrics."
                    )
                    
                    # Setup Excel file structure using openpyxl engine
                    excel_buffer = io.BytesIO()
                    
                    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                        # Tab 1: Overview
                        overview_rows = [
                            ("Ticker Symbol", info['symbol']),
                            ("Long Name", info['name']),
                            ("Sector", info['sector']),
                            ("Industry", info['industry']),
                            ("Current Price", info['current_price']),
                            ("Previous Close", info['previous_close']),
                            ("52-Week High", info['fifty_two_week_high']),
                            ("52-Week Low", info['fifty_two_week_low']),
                            ("Market Capitalization", info['market_cap']),
                            ("Trading Volume", info['volume']),
                            ("Currency code", info['currency']),
                            ("Export Timestamp", datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                        ]
                        excel_overview = pd.DataFrame(overview_rows, columns=['Metric Field', 'Value'])
                        excel_overview.to_excel(writer, sheet_name='Profile & Summary', index=False)
                        
                        # Tab 2: Historical Prices
                        hist_data.to_excel(writer, sheet_name='Historical Price')
                        
                        # Tab 3: Technical Indicators
                        df_indicators.to_excel(writer, sheet_name='Technical Indicators')
                        
                        # Tab 4: Risk Analysis
                        risk_df.to_excel(writer, sheet_name='Risk Analysis', index=False)
                        
                        # Perform premium openpyxl styling customizations inside the Context Manager
                        workbook = writer.book
                        
                        # Style headers
                        header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid') # Navy Blue
                        header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF') # Bold White
                        center_align = Alignment(horizontal='center', vertical='center')
                        
                        for sheet_name in workbook.sheetnames:
                            sheet = workbook[sheet_name]
                            # Style row headers (Row 1)
                            for col_idx in range(1, sheet.max_column + 1):
                                cell = sheet.cell(row=1, column=col_idx)
                                cell.fill = header_fill
                                cell.font = header_font
                                cell.alignment = center_align
                                
                            # Auto-adjust column widths with extra buffer margins
                            for col in sheet.columns:
                                max_len = 0
                                col_letter = get_column_letter(col[0].column)
                                for cell in col:
                                    val = str(cell.value or '')
                                    if len(val) > max_len:
                                        max_len = len(val)
                                sheet.column_dimensions[col_letter].width = max(max_len + 3, 13)
                                
                    st.download_button(
                        label="📥 Generate & Download Excel Report (xlsx)",
                        data=excel_buffer.getvalue(),
                        file_name=f"{ticker_input}_full_report.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                    
                # Render previews of data structures below export panels
                st.markdown("---")
                st.markdown("### Ledger Data Preview")
                st.dataframe(df_indicators.tail(15), use_container_width=True)
