
# Volatility-Adjusted Momentum Portfolio Simulator

### Financial Modeling | Group BY

## Project Overview

This interactive application was developed as part of the
Financial Modeling group assignment.

It allows investors to investigate how different investment
assumptions affect the historical performance of a long-only,
volatility-adjusted momentum strategy.

The strategy aims to outperform the S&P 500 Total Return
Index after transaction costs.

## Live Application

[Open the Streamlit application](https://momentum-portfolio-group-by.streamlit.app/)

## Target Investor

The strategy is designed for US defined-benefit pension
funds seeking a satellite equity allocation alongside
a passive S&P 500 mandate.

## Original Strategy Assumptions

| Parameter | Default |
|---|---|
| Lookback period | 140 trading days |
| Rebalancing frequency | 21 trading days |
| Number of stocks | 5 |
| Target weight per stock | 20% |
| Transaction costs | 0.10% |
| Initial portfolio value | USD 100,000 |
| Backtesting period | January 2018 - July 2026 |
| Benchmark | S&P 500 Total Return Index |

## Application Features

- Interactive investment assumptions
- Historical portfolio backtesting
- Key performance indicators
- Cumulative performance comparison
- Risk and drawdown analysis
- Annual return comparisons
- Financial performance glossary
- Data quality diagnostics
- Strategy limitations
- Scenario comparison and sensitivity analysis
- Reset to original strategy assumptions

## Investment Methodology

The strategy ranks eligible historical S&P 500 constituents
according to their volatility-adjusted momentum scores.

The highest-scoring stocks receive equal target weights.
Scheduled trades are executed at the following trading
day's opening prices.

The portfolio is long-only, with no leverage,
borrowing or short selling.

## Data Sources

- Yahoo Finance: adjusted daily stock prices and benchmark.
- Historical S&P 500 membership snapshots.
- FRED: 3-month US Treasury bill rate (DTB3).

## Repository Structure

- app.py: Streamlit user interface.
- strategy.py: Financial model and backtesting engine.
- requirements.txt: Required Python libraries.
- .streamlit/config.toml: Application theme.
- README.md: Project documentation.

## Running the Application Locally

Clone the repository:

```bash
git clone https://github.com/mariapblm-svg/momentum-portfolio-app.git
cd momentum-portfolio-app
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Launch the application:

```bash
streamlit run app.py
```

An internet connection is required to retrieve historical
financial data.

The first backtest may take longer because historical
prices must be downloaded. Subsequent simulations can
reuse cached data.

## AI Assistance

OpenAI ChatGPT was used to assist with understanding the
original Python notebook, adapting the financial model
into reusable functions, developing the Streamlit
interface, debugging, visualization and documentation.

The application builds upon the investment strategy
and financial methodology developed by Group BY.

## Disclaimer

This application was developed for educational purposes.

Historical simulations are subject to data limitations,
implementation assumptions and potential biases.

Past performance does not guarantee future results.
The application does not provide investment advice.
