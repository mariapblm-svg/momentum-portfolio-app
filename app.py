import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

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

    a1, a2, a3, a4 = st.columns(4)

    a1.metric("Lookback", f"{lookback} days")

    a2.metric("Rebalancing", f"{rebalance_days} days")

    a3.metric("Portfolio Holdings", n_long)

    a4.metric("Transaction Cost", f"{transaction_cost_pct:.2f}%")

    st.caption(
        f"Equal target weight per stock: {1 / n_long:.2%} | "
        "Long only | No leverage | USD"
    )

    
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

        # Key performance indicators

        st.subheader("Portfolio Overview")

        perf = output["perf"]
        # Retrieves the numerical performance table from strategy.py.

        col1, col2, col3, col4 = st.columns(4)
        # Divides the available space into four columns so that our performance indicators appear next to one another instead of vertically.

        col1.metric(
            "Annualized Return",
            f"{perf.loc['Annualized average return', 'Strategy']:.2%}",
            delta=f"{100 * (perf.loc['Annualized average return', 'Strategy'] - perf.loc['Annualized average return', 'Benchmark']):+.2f} pp"
        )
        # Retrieves a specific value from that table, using the row and column names.

        col2.metric(
            "Annualized Volatility",
            f"{perf.loc['Annualized volatility', 'Strategy']:.2%}",
            delta=f"{100 * (perf.loc['Annualized volatility', 'Strategy'] - perf.loc['Annualized volatility', 'Benchmark']):+.2f} pp",
            delta_color="inverse"
        )
        # delta_color="inverse": For volatility, higher values indicate higher risk, so an increase relative to the benchmark is displayed in red rather than green.

        col3.metric(
            "Sharpe Ratio",
            f"{perf.loc['Sharpe ratio', 'Strategy']:.2f}",
            delta=f"{perf.loc['Sharpe ratio', 'Strategy'] - perf.loc['Sharpe ratio', 'Benchmark']:+.2f}"
        )

        col4.metric(
            "Maximum Drawdown",
            f"{perf.loc['Maximum drawdown', 'Strategy']:.2%}",
            delta=f"{100 * (perf.loc['Maximum drawdown', 'Strategy'] - perf.loc['Maximum drawdown', 'Benchmark']):+.2f} pp"
        )

        st.caption("Changes shown relative to the S&P 500 Total Return Index. pp = percentage points.")

        st.divider()

        # Organize results into tabs

        tab1, tab2, tab3 = st.tabs([
            "Performance",
            "Risk Analysis",
            "Annual Returns"
        ])
        # Organizes the results without making the investor scroll through one extremely long page.

        # Tab 1: Performance

        with tab1:

            st.subheader("Growth of $1 Invested")

            cum = output["cum"]

            fig, ax = plt.subplots(figsize=(12, 5))

            ax.plot(
                cum.index,
                cum["Strategy"],
                label="Momentum Strategy",
                color="#244B79",
                linewidth=2
            )

            ax.plot(
                cum.index,
                cum["Benchmark"],
                label="S&P 500 Total Return",
                color="#94A3B8",
                linewidth=2
            )

            ax.axhline(
                1,
                color="grey",
                linestyle="--",
                linewidth=0.8
            )

            ax.set_xlabel("Year")
            ax.set_ylabel("Value of $1 invested")

            ax.xaxis.set_major_locator(mdates.YearLocator())
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

            ax.grid(alpha=0.2)
            ax.legend(frameon=False)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

            st.subheader("Performance Comparison")

            st.dataframe(output["table_perf"])

        
        # Tab 2: Risk Analysis

        with tab2:

            st.subheader("Portfolio Drawdown")

            st.caption(
                "Percentage decline from the previous "
                "portfolio peak."
            )

            dd = output["dd"] * 100

            fig, ax = plt.subplots(figsize=(12, 4))

            ax.plot(
                dd.index,
                dd["Strategy"],
                color="#244B79",
                label="Momentum Strategy",
                linewidth=1.5
            )

            ax.plot(
                dd.index,
                dd["Benchmark"],
                color="#94A3B8",
                label="S&P 500 Total Return",
                linewidth=1.5
            )

            ax.set_ylabel("Drawdown (%)")
            ax.set_xlabel("Year")

            ax.xaxis.set_major_locator(mdates.YearLocator())
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.set_xlim(dd.index.min(), dd.index.max())

            ax.grid(alpha=0.2)
            ax.legend(frameon=False)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

            st.subheader("Rolling 12-Month Outperformance")

            st.caption(
                "Strategy return minus benchmark return "
                "over the previous 252 trading days."
            )

            active = output["roll_active"] * 100

            fig, ax = plt.subplots(figsize=(12, 4))

            ax.plot(
                active.index,
                active,
                color="#244B79",
                linewidth=1.5
            )

            ax.fill_between(
                active.index,
                active,
                0,
                where=(active >= 0),
                color="#0D9488",
                alpha=0.20,
                interpolate=True
            )

            ax.fill_between(
                active.index,
                active,
                0,
                where=(active < 0),
                color="#B91C1C",
                alpha=0.15,
                interpolate=True
            )

            ax.axhline(
                0,
                color="grey",
                linestyle="--",
                linewidth=0.8
            )

            ax.set_ylabel("Excess return (pp)")
            ax.set_xlabel("Year")

            ax.xaxis.set_major_locator(mdates.YearLocator())
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.set_xlim(active.index.min(), active.index.max())

            ax.grid(alpha=0.2)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)


        # Tab 3: Annual Returns

        with tab3:

            st.subheader("Annual Performance Comparison")

            yearly = output["yearly"]

            fig, ax = plt.subplots(figsize=(12, 5))

            (yearly[["Strategy", "Benchmark"]] * 100).plot(
                kind="bar",
                ax=ax,
                color=["#244B79", "#94A3B8"],
                width=0.75
            )

            ax.set_ylabel("Return (%)")
            ax.set_xlabel("Year")
            ax.axhline(0, color="grey", linewidth=0.8)
            ax.grid(axis="y", alpha=0.2)
            ax.tick_params(axis="x", rotation=0)
            ax.legend(frameon=False)

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

            st.dataframe(
                yearly.apply(
                    lambda column: column.map(
                        lambda value: f"{value:.2%}"
                    )
                )
            )

        st.divider()

        st.caption(
            "Historical performance does not guarantee "
            "future results. This application is intended "
            "for educational purposes."
        )


    except Exception as error:

        st.error(f"Backtest could not be completed: {error}")

else:

    st.info(
        "Select your investment assumptions in the sidebar "
        "and click Run Backtest."
    )
