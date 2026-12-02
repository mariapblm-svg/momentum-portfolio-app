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

# Investment strategy explanation

with st.expander("About the Investment Strategy"):

    st.markdown("""
    ### Investment Objective

    The strategy aims to outperform the S&P 500 Total
    Return Index after transaction costs.

    ### Target Investor

    US defined-benefit pension funds seeking a satellite
    allocation of up to 5% of their equity assets,
    alongside a passive S&P 500 mandate.

    The strategy is intended for investors with a
    long-term investment horizon of at least five years
    who can tolerate tracking error and drawdowns.

    ### Investment Methodology

    1. Identify eligible stocks using historical
       S&P 500 membership.
    2. Calculate volatility-adjusted momentum scores.
    3. Select the highest-scoring eligible stocks.
    4. Assign equal target weights.
    5. Execute scheduled trades at the following
       trading day's opening prices.
    6. Repeat at each scheduled rebalancing date.
    """)

    st.latex(
        r"M_{i,t} = "
        r"\frac{P_{i,t}/SMA_{i,t}-1}"
        r"{\sigma_{i,t}\sqrt{252}}"
    )

    st.caption(
        "Momentum measures the price relative to its "
        "trailing moving average, adjusted for "
        "annualized historical volatility."
    )

    st.markdown("""
    ### Portfolio Constraints

    - Long-only equity positions.
    - No borrowing, leverage or short selling.
    - Equal target weights at rebalancing.
    - Initial portfolio value of $100,000.
    - Base currency: USD.
    - Cash earns no interest.
    - Transaction costs applied to purchases and sales.
    """)

# Sidebar

# st.session_state: allows to remember information between reruns

st.sidebar.header("Strategy Parameters")

# Original strategy assumptions

defaults = {
    "lookback": 140,
    "rebalance_days": 21,
    "n_long": 5,
    "transaction_cost_pct": 0.1
}

# Initialize the parameter values

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Reset function

def reset_parameters():
    for key, value in defaults.items():
        st.session_state[key] = value

# Rebalancing frequency labels

frequency_labels = {
    5: "5 days - Weekly",
    21: "21 days - Monthly",
    63: "63 days - Quarterly",
    126: "126 days - Semi-annually"
}

with st.sidebar.form("strategy_settings"):

    lookback = st.slider(
        "Lookback period (trading days)",
        min_value=21,
        max_value=252,
        key="lookback",
        help="Historical trading days used to calculate momentum and volatility."
    )

    rebalance_days = st.selectbox(
        "Rebalancing frequency",
        options=[5, 21, 63, 126],
        format_func=lambda x: frequency_labels[x],
        key="rebalance_days",
        help="Number of trading days between scheduled portfolio adjustments."
    )

    n_long = st.slider(
        "Number of stocks",
        min_value=1,
        max_value=30,
        key="n_long",
        help="Number of highest-scoring eligible stocks selected at each rebalance."
    )

    transaction_cost_pct = st.slider(
        "Transaction cost (%)",
        min_value=0.0,
        max_value=0.5,
        step=0.05,
        key="transaction_cost_pct",
        help="Percentage fee applied to the traded value of every purchase and sale."
    )

    transaction_cost = transaction_cost_pct / 100

        compare_original = st.checkbox(
        "Compare with original strategy",
        value=True,
        help="Compare the selected assumptions with the original Group BY strategy."
    )
    
    run = st.form_submit_button(
        "Run Backtest",
        type="primary"
    )

    st.form_submit_button(
        "Reset to Original Strategy",
        on_click=reset_parameters
    )

st.sidebar.caption(
    "Original strategy: 140-day lookback, "
    "monthly rebalancing, 5 stocks and "
    "0.10% transaction costs."
)


# Display selected parameters

if run:

    
    st.subheader("Selected Investment Assumptions")

    a1, a2, a3, a4 = st.columns(4)

    a1.metric("Lookback", f"{lookback} days")

    a2.metric("Rebalancing", f"{rebalance_days} days")

    a3.metric("Target Holdings", n_long)
    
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

        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "Performance",
            "Risk Analysis",
            "Annual Returns",
            "Data & Limitations",
            "Scenario Comparison"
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
            ax.set_xlim(cum.index.min(), cum.index.max())

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

            st.subheader("Performance Comparison")

            st.dataframe(output["table_perf"])
            
            with st.expander("Understanding the Performance Measures"):

                st.markdown("""
                **Annualized Average Return**

                Average daily return scaled to 252
                trading days.

                **Compound Annual Growth Rate (CAGR)**

                Constant annual growth rate that
                reproduces the final portfolio value.

                **Annualized Volatility**

                Measures the variability of returns.
                Higher volatility indicates greater
                uncertainty.

                **Sharpe Ratio**

                Excess return over the risk-free rate
                per unit of excess-return volatility.

                **Beta**

                Measures the strategy's sensitivity
                to benchmark movements.

                **Alpha**

                Annualized regression intercept after
                controlling for exposure to the benchmark.

                **Alpha t-statistic**

                Measures the statistical evidence that
                alpha differs from zero. An absolute
                value around 1.96 is commonly used as
                an approximate 5% significance threshold.

                **Tracking Error**

                Annualized volatility of the difference
                between strategy and benchmark returns.

                **Information Ratio**

                Annualized active return per unit
                of tracking error.

                **Maximum Drawdown**

                Largest percentage decline from a
                previous portfolio peak.
                """)


        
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
        
        # Tab 4: Data and Limitations

        with tab4:

            st.subheader("Data Sources")

            st.markdown("""
            | Data | Source |
            |---|---|
            | Adjusted stock prices | Yahoo Finance |
            | Benchmark | S&P 500 Total Return Index |
            | Historical membership | Historical S&P 500 snapshots |
            | Risk-free rate | FRED - 3-month US Treasury bill |

            Historical prices are adjusted for dividends
            and stock splits. All calculations use daily
            observations in US dollars.
            """)

            st.subheader("Data Quality Diagnostics")

            diagnostics = output["diagnostics"]

            formatted_diagnostics = {}

            for key, value in diagnostics.items():

                if "coverage" in key.lower():
                    formatted_diagnostics[key] = f"{value:.2%}"

                else:
                    formatted_diagnostics[key] = str(value)

            st.table(formatted_diagnostics)

            st.caption(
                "Coverage measures the proportion of the "
                "annual investment universe with valid "
                "and eligible momentum scores at signal dates."
            )

            st.subheader("Strategy Limitations")

            st.markdown("""
            **Concentration Risk**

            A small number of holdings increases
            exposure to company-specific risks.

            **Momentum Reversal Risk**

            Previously strong-performing stocks can
            experience sudden trend reversals.

            **Residual Survivorship Bias**

            Historical membership reduces survivorship
            bias, but unavailable delisted securities
            and historical ticker changes may still
            affect the results.

            **Missing Price Assumptions**

            If a held stock has no closing price,
            liquidation is simulated at its previous
            closing price. Actual proceeds may differ.

            **Implementation Risk**

            The model assumes fractional adjusted-price
            units, immediate reinvestment of sale
            proceeds and proportional transaction costs.
            Actual execution costs and market impact
            may differ.

            **Historical Performance**

            Results depend on the selected historical
            period and investment assumptions.
            Past performance does not guarantee
            future results.
            """)

            st.warning(
                "This is a historical simulation, "
                "not a forecast or investment recommendation."
            )


        
        # Tab 5: Scenario Comparison

        with tab5:

            st.subheader("Strategy Sensitivity Analysis")

            st.write(
                "Compare your selected investment assumptions "
                "with the original Group BY strategy and "
                "the S&P 500 Total Return Index."
            )

            if not compare_original:

                st.info(
                    "Enable 'Compare with original strategy' "
                    "in the sidebar and run the backtest again."
                )

            else:

                try:

                    # Check whether the original settings
                    # are already selected.

                    is_original = (
                        lookback == defaults["lookback"]
                        and rebalance_days == defaults["rebalance_days"]
                        and n_long == defaults["n_long"]
                        and abs(
                            transaction_cost_pct
                            - defaults["transaction_cost_pct"]
                        ) < 1e-8
                    )

                    # Avoid repeating identical calculations.

                    if is_original:

                        original = output

                        st.info(
                            "You are currently using the original "
                            "strategy assumptions. Change a parameter "
                            "to explore an alternative scenario."
                        )

                    else:

                        with st.spinner(
                            "Calculating original strategy..."
                        ):

                            original = run_strategy(
                                historical,
                                lookback=defaults["lookback"],
                                rebalance_days=defaults["rebalance_days"],
                                n_long=defaults["n_long"],
                                transaction_cost=(
                                    defaults["transaction_cost_pct"] / 100
                                )
                            )

                    # Compare investment assumptions

                    st.subheader("Investment Assumptions")

                    st.table({
                        "Parameter": [
                            "Lookback period",
                            "Rebalancing frequency",
                            "Number of stocks",
                            "Transaction cost",
                            "Target weight per stock"
                        ],
                        "Original Strategy": [
                            f"{defaults['lookback']} days",
                            f"{defaults['rebalance_days']} days",
                            str(defaults["n_long"]),
                            f"{defaults['transaction_cost_pct']:.2f}%",
                            f"{1 / defaults['n_long']:.2%}"
                        ],
                        "Selected Strategy": [
                            f"{lookback} days",
                            f"{rebalance_days} days",
                            str(n_long),
                            f"{transaction_cost_pct:.2f}%",
                            f"{1 / n_long:.2%}"
                        ]
                    })

                    # Compare cumulative performance

                    st.subheader("Cumulative Performance Comparison")

                    original_cum = original["cum"]
                    selected_cum = output["cum"]

                    fig, ax = plt.subplots(figsize=(12, 5))

                    ax.plot(
                        original_cum.index,
                        original_cum["Strategy"],
                        label="Original Strategy",
                        color="#244B79",
                        linewidth=2
                    )

                    ax.plot(
                        selected_cum.index,
                        selected_cum["Strategy"],
                        label="Selected Strategy",
                        color="#0D9488",
                        linewidth=2,
                        linestyle="--"
                    )

                    ax.plot(
                        selected_cum.index,
                        selected_cum["Benchmark"],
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

                    ax.xaxis.set_major_locator(
                        mdates.YearLocator()
                    )

                    ax.xaxis.set_major_formatter(
                        mdates.DateFormatter("%Y")
                    )

                    ax.set_xlim(
                        selected_cum.index.min(),
                        selected_cum.index.max()
                    )

                    ax.grid(alpha=0.2)
                    ax.legend(frameon=False)

                    ax.spines["top"].set_visible(False)
                    ax.spines["right"].set_visible(False)

                    fig.tight_layout()

                    st.pyplot(fig)
                    plt.close(fig)

                    # Compare performance measures

                    st.subheader("Performance Comparison")

                    comparison = original["table_perf"][
                        ["Strategy", "Benchmark"]
                    ].copy()

                    comparison = comparison.rename(
                        columns={
                            "Strategy": "Original Strategy"
                        }
                    )

                    comparison.insert(
                        1,
                        "Selected Strategy",
                        output["table_perf"]["Strategy"]
                    )

                    st.dataframe(comparison)

                    # Highlight differences between strategies

                    st.subheader("Impact of Changing Assumptions")

                    original_perf = original["perf"]
                    selected_perf = output["perf"]

                    return_change = (
                        selected_perf.loc[
                            "Annualized average return", "Strategy"
                        ]
                        - original_perf.loc[
                            "Annualized average return", "Strategy"
                        ]
                    )

                    volatility_change = (
                        selected_perf.loc[
                            "Annualized volatility", "Strategy"
                        ]
                        - original_perf.loc[
                            "Annualized volatility", "Strategy"
                        ]
                    )

                    sharpe_change = (
                        selected_perf.loc[
                            "Sharpe ratio", "Strategy"
                        ]
                        - original_perf.loc[
                            "Sharpe ratio", "Strategy"
                        ]
                    )

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Change in Annualized Return",
                        f"{return_change * 100:+.2f} pp"
                    )

                    c2.metric(
                        "Change in Volatility",
                        f"{volatility_change * 100:+.2f} pp"
                    )

                    c3.metric(
                        "Change in Sharpe Ratio",
                        f"{sharpe_change:+.2f}"
                    )

                    st.caption(
                        "Differences are calculated as the "
                        "selected strategy minus the original "
                        "strategy. Both use the same historical data."
                    )

                    st.info(
                        "Sensitivity analysis illustrates historical "
                        "risk-return trade-offs. It should not be "
                        "used solely to select the parameters that "
                        "performed best in the past."
                    )

                except Exception as error:

                    st.error(
                        f"Scenario comparison could not be completed: {error}"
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
