# 📈 FinVue | Stock Price Tracking & Analysis Dashboard

FinVue is an interactive financial analytics dashboard built with **Python, Streamlit, Plotly, and Yahoo Finance API**. It enables users to monitor stock performance, perform technical analysis, evaluate risk metrics, compare multiple stocks, and generate downloadable reports through a modern and responsive interface.

---

## 🚀 Features

### 📊 Market Overview

* Real-time stock information
* Current Price, Previous Close, Day High/Low
* Market Capitalization
* Trading Volume
* 52-Week High & Low

### 📈 Technical Analysis

* 20-Day, 50-Day, and 200-Day Moving Averages
* Bollinger Bands
* Relative Strength Index (RSI)
* MACD (Moving Average Convergence Divergence)
* Interactive Candlestick Charts

### 📉 Risk Analysis

* Daily Returns
* CAGR (Compound Annual Growth Rate)
* Annualized Volatility
* Sharpe Ratio
* Maximum Drawdown

### 🔄 Multi-Stock Comparison

* Compare multiple stocks simultaneously
* Normalized performance tracking
* Risk vs Return comparison

### 📋 Market Movers

* Top Gainers
* Top Losers
* Most Active Stocks

### 📥 Export Reports

* CSV Export
* Multi-sheet Excel Reports
* Professional report formatting using OpenPyXL

---

## 🛠️ Technology Stack

| Category             | Tools                    |
| -------------------- | ------------------------ |
| Programming          | Python                   |
| Dashboard            | Streamlit                |
| Data Analysis        | Pandas, NumPy            |
| Visualization        | Plotly                   |
| Financial Data       | Yahoo Finance (yFinance) |
| Technical Indicators | TA Library               |
| Reporting            | OpenPyXL                 |

---

## 📁 Project Structure

```text
stock_dashboard/
├── app.py
├── requirements.txt
├── README.md
└── utils/
    ├── __init__.py
    ├── data_fetcher.py
    ├── indicators.py
    └── risk_metrics.py
```

---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/yourusername/finvue-stock-dashboard.git
cd finvue-stock-dashboard
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Environment

Windows:

```bash
venv\Scripts\activate
```

macOS/Linux:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
streamlit run app.py
```

The application will launch at:

```text
http://localhost:8501
```

---

## 📊 Key Metrics Implemented

* Moving Averages (SMA)
* Bollinger Bands
* RSI
* MACD
* CAGR
* Volatility
* Sharpe Ratio
* Maximum Drawdown

---

## 🎯 Skills Demonstrated

* Data Analytics
* Financial Analysis
* Data Visualization
* Dashboard Development
* API Integration
* Risk Analysis
* Python Programming

---

## 🌐 Deployment

The application can be deployed on Streamlit Community Cloud.

1. Push the project to GitHub.
2. Connect the repository with Streamlit Cloud.
3. Select `app.py` as the entry point.
4. Deploy and share the public URL.

---

## 📌 Project Objective

This project was developed to strengthen practical skills in financial data analysis, dashboard development, data visualization, and real-time API integration while building a portfolio-ready analytics application.
