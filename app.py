
import streamlit as st
from strategy import load_data, run_strategy

# Page configuration

st.set_page_config(
    page_title="Momentum Portfolio Simulator",
    page_icon="📈",
    layout="wide"
)

# Cache historical financial data

@st.cache_data(show_spinner=False)
def get_historical_data():
    return load_data()

# Application introduction

st.title("Volatility-Adjusted Momentum")

st.subheader("Financial Modeling | Group BY")

st.write(
    "Explore how different investment assumptions affect "
    "the historical performance of our momentum strategy."
)

st.caption(
    "Backtesting period: January 2018 – July 2026 | "
    "Benchmark: S&P 500 Total Return Index"
)

# Sidebar

st.sidebar.header("Strategy Parameters")

with st.sidebar.form("strategy_settings"):

    lookback = st.slider(
        "Lookback period (trading days)",
        min_value=21,
        max_value=252,
        value=140
    )

    rebalance_days = st.selectbox(
        "Rebalancing frequency (trading days)",
        options=[5, 21, 63, 126],
        index=1
    )

    n_long = st.slider(
        "Number of stocks",
        min_value=1,
        max_value=30,
        value=5
    )

    transaction_cost_pct = st.slider(
        "Transaction cost (%)",
        min_value=0.0,
        max_value=0.5,
        value=0.1,
        step=0.05
    )

    transaction_cost = transaction_cost_pct / 100

    run = st.form_submit_button("Run Backtest")

# Display selected parameters

if run:

    st.subheader("Selected Investment Assumptions")

    st.write("Lookback period:", lookback)
    st.write("Rebalancing frequency:", rebalance_days)
    st.write("Number of stocks:", n_long)
    st.write("Transaction cost:", transaction_cost_pct, "%")

    
    try:

        with st.spinner("Loading historical financial data..."):
            historical = get_historical_data()

        with st.spinner("Calculating portfolio performance..."):

            output = run_strategy(
                historical,
                lookback=lookback,
                rebalance_days=rebalance_days,
                n_long=n_long,
                transaction_cost=transaction_cost
            )

        st.success("Backtest completed successfully!")

        st.subheader("Cumulative Portfolio Performance")

        st.line_chart(output["cum"])

        st.subheader("Performance Comparison")

        st.dataframe(output["table_perf"])

    except Exception as error:

        st.error(f"Backtest could not be completed: {error}")

else:

    st.info(
        "Select your investment assumptions in the sidebar "
        "and click Run Backtest."
    )
