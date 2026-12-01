
import streamlit as st

st.set_page_config(
    page_title="Momentum Portfolio Simulator",
    layout="wide"
)

st.title("Volatility-Adjusted Momentum")

st.subheader("Financial Modeling | Group BY")

st.write(
    "Welcome to our interactive portfolio simulator."
)

st.sidebar.header("Strategy Parameters")

lookback = st.sidebar.slider(
    "Lookback period (trading days)",
    min_value=21,
    max_value=252,
    value=140
)

st.write("Selected lookback period:", lookback)
