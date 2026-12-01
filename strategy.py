"""Financial Modeling | Group BY.
App backend adapted from the group's investor prospectus notebook.
Original financial formulas, execution rules and validation retained.
"""

import numpy as np
import pandas as pd
import yfinance as yf

# Historical data period (end date exclusive)

start_download = '2017-01-01'
start_backtest = '2018-01-01'
end_download = '2026-08-01'


# Adjustable strategy parameters are passed to run_strategy().

# Portfolio assumptions

initial_cash = 100000.0
trading_days = 252

benchmark_ticker = '^SP500TR'
batch_size = 100

# Base currency: USD.
# Cash earns no interest.
# Borrowing and short selling are prohibited.
# Fractional adjusted-price units are permitted.

membership_url = (
    'https://raw.githubusercontent.com/fja05680/sp500/master/'
    'S%26P%20500%20Historical%20Components%20%26%20Changes%20%28Updated%29.csv'
)

# Permanently exclude stocks after three consecutive
# trading days with missing closing prices.

missing_limit = 3

def build_annual_universe(history, first_year, last_year):

    history = history.copy()

    history['date'] = pd.to_datetime(history['date'])

    history = history.sort_values('date')

    if history['date'].iloc[-1].year < last_year:

        raise ValueError(
            'Historical membership file does not reach the final year.'
        )

    annual = {}

    snapshot_dates = {}

    for year in range(first_year, last_year + 1):

        cutoff = pd.to_datetime(f'{year}-01-01')

        # LOOK-AHEAD BIAS:
        # Use membership information available at the
        # beginning of the corresponding year.

        available = history[
            history['date'] <= cutoff
        ]

        if len(available) == 0:

            raise ValueError(
                f'No membership snapshot for {year}.'
            )

        row = available.iloc[-1]

        if (cutoff - row['date']).days > 90:

            raise ValueError(
                f'Stale membership snapshot for {year}.'
            )

        if pd.isna(row['tickers']):

            raise ValueError(
                f'Empty membership snapshot for {year}.'
            )

        # Convert ticker symbols to Yahoo Finance format.
        # Preserve historical ticker identifiers.

        symbols = sorted(
            set(
                t.strip().replace('.', '-')
                for t in row['tickers'].split(',')
                if t.strip()
            )
        )

        # Retain one share class per company when both
        # share classes are present.

        for keep, remove in [
            ('GOOGL', 'GOOG'),
            ('FOXA', 'FOX'),
            ('NWSA', 'NWS'),
            ('DISCA', 'DISCK'),
            ('UAA', 'UA')
        ]:

            if keep in symbols and remove in symbols:

                symbols.remove(remove)

        # Validate membership count.

        if len(symbols) < 450 or len(symbols) > 510:

            raise ValueError(
                f'Unexpected membership count for {year}: '
                f'{len(symbols)}.'
            )

        annual[year] = symbols

        snapshot_dates[year] = row['date']

    return annual, snapshot_dates

# Download daily opening and closing prices adjusted
# for dividends and stock splits.

def download_prices(symbols):

    try:

        data = yf.download(
            symbols,
            start=start_download,
            end=end_download,
            interval='1d',
            auto_adjust=True,
            progress=False,
            threads=8,
            multi_level_index=True
        )

        if data is not None and not data.empty:

            return (
                data['Open'].astype(float),
                data['Close'].astype(float)
            )

    except Exception as error:

        print(
            'WARNING: API download failed:',
            symbols,
            error
        )

    return (
        pd.DataFrame(columns=symbols, dtype=float),
        pd.DataFrame(columns=symbols, dtype=float)
    )

# Portfolio equity = Cash + Market Value of Long Positions.
#
# Intended order quantities are determined using the
# previous closing prices and portfolio equity.
#
# Scheduled orders are executed at the next day's opening price.
#
# Purchases are restricted to available cash, including fees.
#
# MISSING DATA ASSUMPTION:
# If a held stock has a missing closing price, simulate
# liquidation on that day at the previous closing price.
#
# The liquidation price is assumed rather than observed.
# Actual delisting or acquisition proceeds may differ.

def run_backtest(
    prices,
    open_prices,
    dates,
    execution_weights,
    execution_flag,
    initial_cash,
    transaction_cost
):

    # ----------------------------------------------------------
    # Initialize the portfolio
    # ----------------------------------------------------------

    units = pd.Series(
        0.0,
        index=prices.columns
    )

    cash = initial_cash

    nav_start = initial_cash

    # Maintain an audit trail of missing-data liquidations.

    missing_events = []

    # Store previous closing prices for order sizing
    # and assumed missing-price liquidations.

    previous_close = prices.shift(1)

    # Store actual daily portfolio weights.

    portfolio_weights = pd.DataFrame(
        0.0,
        index=dates,
        columns=prices.columns
    )

    # Store daily backtesting results.

    results = pd.DataFrame(
        0.0,
        index=dates,
        columns=[
            'gross_return',
            'net_return',
            'nav',
            'cash',
            'turnover',
            'fees',
            'executed'
        ]
    )

    # Iterate through every trading day.

    for date in dates:

        fees = 0.0

        traded_notional = 0.0

        executed = 0

        # ======================================================
        # EXECUTE SCHEDULED ORDERS AT TODAY'S OPEN
        # ======================================================

        today_open = open_prices.loc[date]

        if execution_flag.loc[date] == 1:

            target = execution_weights.loc[date]

            selected = target != 0

            old_close = previous_close.loc[date]

            # Initialize target position quantities.

            target_units = pd.Series(
                0.0,
                index=prices.columns
            )

            # LOOK-AHEAD BIAS:
            # Determine intended quantities using previous
            # closing prices and portfolio equity.

            target_units.loc[selected] = (
                target.loc[selected] *
                nav_start /
                old_close.loc[selected]
            )

            # Calculate intended trades.

            trades = target_units - units

            traded = trades != 0

            # DATA QUALITY:
            # Cancel the scheduled rebalance if a necessary
            # opening price is unavailable.

            if today_open.loc[traded].isna().sum() > 0:

                print(
                    f'WARNING: Rebalance cancelled on '
                    f'{date}: missing open.'
                )

            else:

                # ==============================================
                # EXECUTE SALES FIRST
                # ==============================================

                # Execute sales before purchases so that
                # sale proceeds can finance new holdings.

                sell = trades < 0

                sell_units = -trades.loc[sell]

                sell_values = (
                    sell_units *
                    today_open.loc[sell]
                )

                sell_notional = sell_values.sum()

                sell_fee = (
                    transaction_cost *
                    sell_notional
                )

                cash = (
                    cash +
                    sell_notional -
                    sell_fee
                )

                units.loc[sell] = (
                    units.loc[sell] -
                    sell_units
                )

                # ==============================================
                # CALCULATE INTENDED PURCHASES
                # ==============================================

                buy = trades > 0

                planned_buy_units = trades.loc[buy]

                planned_buy_values = (
                    planned_buy_units *
                    today_open.loc[buy]
                )

                # Include transaction costs when calculating
                # the total cash required.

                planned_cost = (
                    planned_buy_values.sum() *
                    (1 + transaction_cost)
                )

                # ==============================================
                # PREVENT ACCIDENTAL BORROWING
                # ==============================================

                # NO BORROWING:
                # If intended purchases exceed available cash,
                # proportionally reduce all purchase orders.

                buy_scale = 1.0

                if planned_cost > 0:

                    buy_scale = min(
                        1.0,
                        max(0.0, cash) / planned_cost
                    )

                actual_buy_units = (
                    planned_buy_units *
                    buy_scale
                )

                buy_values = (
                    actual_buy_units *
                    today_open.loc[buy]
                )

                buy_notional = buy_values.sum()

                buy_fee = (
                    transaction_cost *
                    buy_notional
                )

                # ==============================================
                # EXECUTE AFFORDABLE PURCHASES
                # ==============================================

                cash = (
                    cash -
                    buy_notional -
                    buy_fee
                )

                units.loc[buy] = (
                    units.loc[buy] +
                    actual_buy_units
                )

                fees += sell_fee + buy_fee

                traded_notional += (
                    sell_notional +
                    buy_notional
                )

                executed = 1

        # ------------------------------------------------------
        # Verify absence of borrowing and short selling
        # ------------------------------------------------------

        if (
            cash < -1e-8 or
            (units < -1e-12).sum() > 0
        ):

            raise ValueError(
                f'Borrowing or short position on {date}.'
            )

        # Correct negligible floating-point rounding errors.

        if cash < 0:

            cash = 0.0

        # ======================================================
        # LIQUIDATE POSITIONS WITH MISSING CLOSING PRICES
        # ======================================================

        # Identify held stocks with missing closing prices.

        missing_close = (
            (units > 0) &
            prices.loc[date].isna()
        )

        if missing_close.any():

            # MISSING DATA ASSUMPTION:
            # Assume liquidation at the previous closing price
            # on the day the missing closing price is detected.
            #
            # This is not an observed transaction.
            #
            # LOOK-AHEAD BIAS:
            # No future prices are used.
            # Missing-close liquidation occurs after the
            # scheduled opening trades have been completed.

            assumed_prices = previous_close.loc[
                date,
                missing_close
            ]

            # Verify that a previous closing price exists.

            if assumed_prices.isna().any():

                raise ValueError(
                    f'No previous close for assumed '
                    f'liquidation on {date}.'
                )

            # Calculate assumed liquidation proceeds.

            sale_values = (
                units.loc[missing_close] *
                assumed_prices
            )

            sale = sale_values.sum()

            fee = (
                transaction_cost *
                sale
            )

            # Add assumed sale proceeds to cash,
            # after deducting transaction costs.

            cash += sale - fee

            fees += fee

            traded_notional += sale

            # Record missing-data liquidations.

            for ticker in sale_values.index:

                missing_events.append(
                    (
                        date,
                        ticker,
                        'assumed_sale_at_previous_close',
                        assumed_prices.loc[ticker],
                        sale_values.loc[ticker],
                        transaction_cost *
                        sale_values.loc[ticker]
                    )
                )

                print(
                    f'WARNING: {ticker} sold at assumed '
                    f'previous close on {date}.'
                )

            # Remove the liquidated positions.

            units.loc[missing_close] = 0.0

        # ======================================================
        # VALUE THE PORTFOLIO AT TODAY'S CLOSE
        # ======================================================

        # Value the remaining holdings using observable
        # closing prices.

        held = units != 0

        position_values = (
            units.loc[held] *
            prices.loc[date, held]
        )

        # Calculate total portfolio equity.

        nav_end = (
            cash +
            position_values.sum()
        )

        if (
            not np.isfinite(nav_end) or
            nav_end <= 0
        ):

            raise ValueError(
                f'Nonpositive portfolio equity on {date}.'
            )

        # Verify that equity exposure does not exceed 100%.

        if position_values.sum() / nav_end > 1.0 + 1e-10:

            raise ValueError(
                f'Equity exposure exceeds 100% on {date}.'
            )

        # ======================================================
        # CALCULATE DAILY PORTFOLIO RETURNS
        # ======================================================

        # Net return includes transaction costs.

        net_return = (
            nav_end / nav_start - 1
        )

        # Gross daily return excludes today's transaction costs.

        gross_return = (
            (nav_end + fees) / nav_start - 1
        )

        # WEIGHT DRIFT:
        # Portfolio weights change naturally between
        # scheduled rebalancing dates.

        portfolio_weights.loc[date, held] = (
            position_values / nav_end
        )

        # Record daily portfolio results.

        results.loc[date] = [
            gross_return,
            net_return,
            nav_end,
            cash,
            traded_notional / nav_start,
            fees / nav_start,
            executed
        ]

        # Update starting equity for the next trading day.

        nav_start = nav_end

    # ----------------------------------------------------------
    # Record missing-data events
    # ----------------------------------------------------------

    audit = pd.DataFrame(
        missing_events,
        columns=[
            'date',
            'ticker',
            'event',
            'assumed_price',
            'gross_proceeds',
            'fee'
        ]
    )

    # All missing-close positions are assumed liquidated.
    # Retain this variable for consistency with diagnostics.

    unresolved = []

    return (
        results,
        portfolio_weights,
        audit,
        unresolved
    )

def regress(y, x):
    """OLS of y on a constant and x. Returns coefficients and t-statistics."""
    X = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    s2 = resid @ resid / (len(y) - 2)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return coef, coef / se


def load_data():
    """Download and clean the fixed historical sample once."""
    membership_history = pd.read_csv(membership_url)

    annual_tickers, membership_snapshot_dates = build_annual_universe(
        membership_history,
        pd.to_datetime(start_backtest).year,
        (
            pd.to_datetime(end_download) -
            pd.Timedelta(days=1)
        ).year
    )


    # Construct the complete download universe.
    # Annual membership determines eligibility for selection.

    sp500_tickers = sorted(
        set(
            ticker
            for symbols in annual_tickers.values()
            for ticker in symbols
        )
    )
    # --------------------------------------------------------------
    # Download benchmark prices
    # --------------------------------------------------------------

    # Use the benchmark's trading calendar as the common
    # calendar for all securities.

    _, benchmark = download_prices([benchmark_ticker])

    benchmark_prices = benchmark.reindex(
        columns=[benchmark_ticker]
    )[benchmark_ticker].dropna()

    # Retry unsuccessful benchmark download.

    if len(benchmark_prices) == 0:

        _, benchmark = download_prices([benchmark_ticker])

        benchmark_prices = benchmark.reindex(
            columns=[benchmark_ticker]
        )[benchmark_ticker].dropna()

    # Validate benchmark data.

    if len(benchmark_prices) == 0:
        raise ValueError('Benchmark download failed.')

    if benchmark_prices.index[-1] != pd.to_datetime('2026-07-31'):

        raise ValueError(
            'Benchmark does not reach July 31, 2026.'
        )

    # --------------------------------------------------------------
    # Download stock prices
    # --------------------------------------------------------------

    open_prices = pd.DataFrame(
        index=benchmark_prices.index,
        columns=sp500_tickers,
        dtype=float
    )

    prices = open_prices.copy()

    # Download stocks in batches.

    for i in range(0, len(sp500_tickers), batch_size):

        batch = sp500_tickers[i:i + batch_size]

        op, cl = download_prices(batch)

        op = op.reindex(
            index=prices.index,
            columns=batch
        )

        cl = cl.reindex(
            index=prices.index,
            columns=batch
        )

        for ticker in batch:

            open_prices[ticker] = op[ticker].astype(float)

            prices[ticker] = cl[ticker].astype(float)

    # --------------------------------------------------------------
    # Retry unsuccessful downloads
    # --------------------------------------------------------------

    for ticker in sp500_tickers:

        if (
            len(prices[ticker].dropna()) == 0 or
            len(open_prices[ticker].dropna()) == 0
        ):

            op, cl = download_prices([ticker])

            op = op.reindex(
                index=prices.index,
                columns=[ticker]
            )

            cl = cl.reindex(
                index=prices.index,
                columns=[ticker]
            )

            # Only replace existing data if the retry succeeds.

            if len(op[ticker].dropna()) > 0:

                open_prices[ticker] = op[ticker].astype(float)

            if len(cl[ticker].dropna()) > 0:

                prices[ticker] = cl[ticker].astype(float)

    # --------------------------------------------------------------
    # Data quality and missing observations
    # --------------------------------------------------------------

    # LOOK-AHEAD BIAS:
    # Missing prices are not filled using future observations.
    #
    # Retain trading dates even when individual stocks
    # have missing observations.
    #
    # Exclude nonpositive and infinite prices.

    prices = prices[
        (prices > 0) &
        (prices < np.inf)
    ]

    open_prices = open_prices[
        (open_prices > 0) &
        (open_prices < np.inf)
    ]

    # Identify securities with no available historical data.

    failed = prices.columns[
        prices.isna().sum() == len(prices)
    ]

    failed_open = open_prices.columns[
        open_prices.isna().sum() == len(open_prices)
    ]

    if len(failed) > 0:

        print(
            'WARNING: No closing prices after retry:',
            list(failed)
        )

    if len(failed_open) > 0:

        print(
            'WARNING: No opening prices after retry:',
            list(failed_open)
        )
    backtest_dates = prices.index[
        (prices.index >= pd.to_datetime(start_backtest)) &
        (prices.index < pd.to_datetime(end_download))
    ]
    # 3-month US Treasury bill rate (% per year) from FRED
    rf_url = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3'
    tbill = pd.read_csv(rf_url, index_col=0, parse_dates=True, na_values='.').iloc[:, 0]
    tbill = tbill.ffill()                                        # holidays: keep the last known rate

    rf_daily = (1 + tbill / 100) ** (1 / trading_days) - 1      # annual -> daily
    rf_daily = rf_daily.shift(1)                                 # rate known before each trading day
    rf_daily = rf_daily.reindex(backtest_dates, method='ffill')

    return {
        'prices': prices,
        'open_prices': open_prices,
        'benchmark_prices': benchmark_prices,
        'annual_tickers': annual_tickers,
        'membership_snapshot_dates': membership_snapshot_dates,
        'rf_daily': rf_daily,
        'failed': list(failed),
        'failed_open': list(failed_open),
    }


def run_strategy(historical, lookback=140, rebalance_days=21,
                 n_long=5, transaction_cost=0.001):
    """Calculate the strategy for the submitted investor assumptions."""
    if not 21 <= lookback <= 252:
        raise ValueError('Lookback must be between 21 and 252 trading days.')
    if rebalance_days not in (5, 21, 63, 126):
        raise ValueError('Unsupported rebalancing frequency.')
    if not 1 <= n_long <= 30 or not 0 <= transaction_cost <= 0.005:
        raise ValueError('Number of stocks or transaction cost out of range.')

    prices = historical['prices']
    open_prices = historical['open_prices']
    benchmark_prices = historical['benchmark_prices']
    annual_tickers = historical['annual_tickers']
    rf_daily = historical['rf_daily']

    if len(benchmark_prices) < lookback + 2:

        raise ValueError(
            'Benchmark download failed or history too short.'
        )
    # Calculate daily arithmetic stock returns
    # --------------------------------------------------------------

    stock_returns = prices / prices.shift(1) - 1

    # --------------------------------------------------------------
    # Calculate the 140-day simple moving average
    # --------------------------------------------------------------

    moving_average = prices.rolling(
        window=lookback
    ).mean()

    # --------------------------------------------------------------
    # Calculate price momentum
    # --------------------------------------------------------------

    price_momentum = (
        prices / moving_average - 1
    )

    # --------------------------------------------------------------
    # Calculate annualized volatility
    # --------------------------------------------------------------

    # 140 closing prices produce 139 daily returns.
    # Annualize volatility using 252 trading days.

    rolling_volatility = stock_returns.rolling(
        window=lookback - 1
    ).std() * np.sqrt(trading_days)

    # --------------------------------------------------------------
    # Calculate the momentum score
    # --------------------------------------------------------------

    # Momentum score = Price momentum / Annualized volatility.
    #
    # LOOK-AHEAD BIAS:
    # Both calculations use trailing historical observations.
    #
    # Exclude zero-volatility stocks to avoid division by zero.

    momentum_score = (
        price_momentum /
        rolling_volatility[rolling_volatility > 0]
    )

    # --------------------------------------------------------------
    # Define the backtesting period
    # --------------------------------------------------------------

    # Historical observations from 2017 provide a warm-up period
    # and are excluded from portfolio performance.

    backtest_dates = prices.index[
        (prices.index >= pd.to_datetime(start_backtest)) &
        (prices.index < pd.to_datetime(end_download))
    ]

    if (
        len(backtest_dates) < 3 or
        len(prices.loc[:backtest_dates[0]]) < lookback
    ):

        raise ValueError(
            'Insufficient evaluation or warm-up data.'
        )
    # Initialize target weights for all stocks.

    signal_weights = pd.DataFrame(
        0.0,
        index=backtest_dates,
        columns=prices.columns
    )

    signal_flag = pd.Series(
        0,
        index=backtest_dates
    )

    coverage = pd.Series(
        index=backtest_dates,
        dtype=float
    )

    # --------------------------------------------------------------
    # Determine daily stock eligibility
    # --------------------------------------------------------------

    # Track consecutive missing closing prices.

    missing_streak = pd.Series(
        0,
        index=prices.columns,
        dtype=int
    )

    # Identify stocks that have already entered an annual universe.

    seen_member = pd.Series(
        False,
        index=prices.columns
    )

    # Track permanently excluded stocks.

    excluded = pd.Series(
        False,
        index=prices.columns
    )

    excluded_on = {}

    # Store daily eligibility.

    eligible_by_date = pd.DataFrame(
        False,
        index=backtest_dates,
        columns=prices.columns
    )

    # Evaluate eligibility chronologically.

    for date in backtest_dates:

        members = annual_tickers[date.year]

        seen_member.loc[members] = True

        # Begin tracking missing observations only after
        # a stock has entered an annual investment universe.

        missing = (
            prices.loc[date].isna() &
            seen_member
        )

        # Increment consecutive missing observations.

        missing_streak.loc[missing] += 1

        # Reset the counter when valid observations return.

        missing_streak.loc[~missing] = 0

        # Permanently exclude stocks after three consecutive
        # trading days with missing closing prices.

        newly_excluded = (
            (missing_streak >= missing_limit) &
            ~excluded
        )

        for ticker in excluded.index[newly_excluded]:

            excluded_on[ticker] = date

        excluded = (
            excluded | newly_excluded
        )

        # LOOK-AHEAD BIAS:
        # Eligibility depends only on information available
        # up to and including the current trading day.

        eligible_by_date.loc[date, members] = (
            ~excluded.loc[members]
        )

    # Generate portfolio allocation signals
    # --------------------------------------------------------------

    # Generate signals every 21 trading days.

    for i in range(
        0,
        len(backtest_dates) - 1,
        rebalance_days
    ):

        date = backtest_dates[i]

        # Select stocks belonging to the current annual universe
        # that have not been permanently excluded.

        candidates = momentum_score.loc[
            date,
            eligible_by_date.loc[date]
        ].dropna()

        candidates = candidates[
            (candidates > -np.inf) &
            (candidates < np.inf)
        ]

        # Record the proportion of the annual universe
        # with valid momentum scores.

        coverage.loc[date] = (
            len(candidates) /
            len(annual_tickers[date.year])
        )

        if len(candidates) < n_long:

            raise ValueError(
                f'Too few eligible stocks on {date}.'
            )

        # Select the highest-scoring stocks.

        for j in range(n_long):

            ticker = candidates.idxmax()

            # Assign equal target weights.
            # With five stocks, each receives a 20% target weight.

            signal_weights.loc[date, ticker] = (
                1.0 / n_long
            )

            candidates = candidates[
                candidates.index != ticker
            ]

        signal_flag.loc[date] = 1

    # --------------------------------------------------------------
    # Delay execution until the next trading day's open
    # --------------------------------------------------------------

    # LOOK-AHEAD BIAS:
    # Day t close: Calculate scores and target weights.
    # Day t+1 open: Execute orders determined using day t information.
    # Day t+1 close: Calculate ending portfolio equity.

    execution_weights = signal_weights.shift(1)

    execution_flag = signal_flag.shift(1)
    (
        results,
        portfolio_weights,
        missing_data_events,
        unresolved_positions
    ) = run_backtest(
        prices,
        open_prices,
        backtest_dates,
        execution_weights,
        execution_flag,
        initial_cash,
        transaction_cost
    )
    # Record permanent stock exclusion dates.

    exclusion_dates = pd.Series(
        excluded_on,
        dtype='datetime64[ns]'
    )

    # Identify successful scheduled rebalancing dates.

    rebalance_dates = results.index[
        results['executed'] == 1
    ]

    if len(rebalance_dates) == 0:

        raise ValueError(
            'No rebalances executed.'
        )

    # --------------------------------------------------------------
    # Verify target portfolio allocations
    # --------------------------------------------------------------

    # Target gross equity exposure = 100%.
    # Target net equity exposure = 100%.
    # Number of target long positions = n_long.
    #
    # Actual holdings may differ from intended targets due to
    # price movements, fees, missing prices and cash constraints.

    for date in rebalance_dates:

        w = execution_weights.loc[date]

        if (
            abs(w.sum() - 1) > 1e-8 or
            abs(w.abs().sum() - 1) > 1e-8 or
            (w > 0).sum() != n_long
        ):

            raise ValueError(
                f'Target allocation check failed on {date}.'
            )

    # --------------------------------------------------------------
    # Verify transaction cost accounting
    # --------------------------------------------------------------

    # Net return = Gross return - Transaction fees / Starting NAV.

    if (
        results['net_return'] -
        results['gross_return'] +
        results['fees']
    ).abs().max() > 1e-8:

        raise ValueError(
            'Return accounting check failed.'
        )

    # --------------------------------------------------------------
    # Verify absence of borrowing and short selling
    # --------------------------------------------------------------

    if results['cash'].min() < -1e-8:

        raise ValueError(
            'Negative cash balance detected.'
        )

    if portfolio_weights.min().min() < -1e-10:

        raise ValueError(
            'Short position detected.'
        )

    if portfolio_weights.sum(axis=1).max() > 1.0 + 1e-10:

        raise ValueError(
            'Equity exposure exceeds 100%.'
        )

    strategy_returns_net = results['net_return']

    strategy_returns_gross = results['gross_return']

    strategy_nav = results['nav']

    turnover = results['turnover']

    transaction_cost_returns = results['fees']

    # Calculate daily benchmark returns over the same period.

    benchmark_returns = (
        benchmark_prices /
        benchmark_prices.shift(1) - 1
    ).loc[backtest_dates].copy()

    # Establish a common starting point.

    benchmark_returns.iloc[0] = 0.0

    # Calculate cumulative benchmark value.

    benchmark_nav = initial_cash * (
        1 + benchmark_returns
    ).cumprod()
    data = pd.DataFrame({
        'Strategy': strategy_returns_net,
        'Benchmark': benchmark_returns,
        'Strategy (gross)': strategy_returns_gross,
        'rf': rf_daily,
    })

    # Statistics exclude the first day (portfolio still in cash, both returns set to 0)
    stats_data = data.iloc[1:]

    if stats_data.isna().any().any():
        raise ValueError('Missing values in the performance inputs.')

    years = len(stats_data) / trading_days
    cum = (1 + data[['Strategy', 'Benchmark']]).cumprod()   # day 1 return is 0, so both start at 1
    def performance(r, b, rf):
        ex, ex_b = r - rf, b - rf
        (alpha_d, beta), (alpha_t, _) = regress(ex.values, ex_b.values)
        active = r - b
        te = active.std() * np.sqrt(trading_days)
        wealth = (1 + r).cumprod()
        return pd.Series({
            'Annualized average return': r.mean() * trading_days,
            'Annualized compound return (CAGR)': wealth.iloc[-1] ** (1 / years) - 1,
            'Annualized volatility': r.std() * np.sqrt(trading_days),
            'Sharpe ratio': ex.mean() / ex.std() * np.sqrt(trading_days),
            'Beta (daily, not annualized)': beta,
            'Alpha (annualized)': alpha_d * trading_days,
            'Alpha t-statistic': alpha_t,
            'Tracking error (annualized)': te,
            'Information ratio': active.mean() * trading_days / te if te > 0 else np.nan,
            'Maximum drawdown': (wealth / wealth.cummax().clip(lower=1) - 1).min(),
        })

    perf = pd.DataFrame({
        'Strategy': performance(stats_data['Strategy'], stats_data['Benchmark'], stats_data['rf']),
        'Benchmark': performance(stats_data['Benchmark'], stats_data['Benchmark'], stats_data['rf']),
    })

    # Measured against itself, the benchmark has beta 1 and no alpha or active risk
    relative_rows = ['Alpha (annualized)', 'Alpha t-statistic',
                     'Tracking error (annualized)', 'Information ratio']
    perf.loc[relative_rows, 'Benchmark'] = np.nan

    # Formatted table for the prospectus
    pct_rows = ['Annualized average return', 'Annualized compound return (CAGR)',
                'Annualized volatility', 'Alpha (annualized)',
                'Tracking error (annualized)', 'Maximum drawdown']
    table_perf = perf.copy().astype(object)
    for row in perf.index:
        fmt = '{:.2%}' if row in pct_rows else '{:.2f}'
        table_perf.loc[row] = ['–' if pd.isna(v) else fmt.format(v) for v in perf.loc[row]]
    yearly = (1 + stats_data[['Strategy', 'Benchmark']]).groupby(stats_data.index.year).prod() - 1
    yearly['Difference'] = yearly['Strategy'] - yearly['Benchmark']

    last = stats_data.index[-1]
    yearly.index = [str(y) if y < last.year else f'{y} (to {last:%b})' for y in yearly.index]
    yearly.index.name = 'Year'
    dd = cum / cum.cummax() - 1
    roll = (1 + stats_data[['Strategy', 'Benchmark']]).rolling(trading_days).apply(np.prod, raw=True) - 1
    roll_active = (roll['Strategy'] - roll['Benchmark']).dropna()

    diagnostics = {
        'Unique historical tickers': len(prices.columns),
        'No closing price data after retry': len(historical['failed']),
        'No opening price data after retry': len(historical['failed_open']),
        'Average eligible coverage at signal dates': float(coverage.mean()),
        'Minimum eligible coverage at signal dates': float(coverage.min()),
        'Permanently excluded tickers': len(exclusion_dates),
        'Cancelled scheduled rebalances': int(signal_flag.sum() - results['executed'].sum()),
        'Assumed missing-price liquidations': len(missing_data_events),
    }
    return {
        'cum': cum,
        'perf': perf,
        'table_perf': table_perf,
        'dd': dd,
        'yearly': yearly,
        'roll_active': roll_active,
        'portfolio_weights': portfolio_weights,
        'results': results,
        'benchmark_nav': benchmark_nav,
        'missing_data_events': missing_data_events,
        'diagnostics': diagnostics,
    }
