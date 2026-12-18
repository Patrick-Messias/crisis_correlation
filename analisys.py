import polars as pl, numpy as np
from plots import plot_lines
from scipy.optimize import minimize
from itertools import combinations
from data import load_data
from bisect import bisect_left

# Metrics (sharpe, sortino, drawdown)
# risk-free rate (\(R_{f}\)) in the Sharpe ratio is typically represented by the yield on short-term government 
# debt—most commonly U.S. Treasury bills (such as 30-day, 90-day, or 1-year T-bills) average can be used
def calculate_sharpe_ratio(returns, risk_free_rate=0.0):
    excess_returns = returns - risk_free_rate
    return excess_returns.mean() / excess_returns.std()

def calculate_sortino_ratio(returns, risk_free_rate=0.0):
    excess_returns = returns - risk_free_rate
    downside_returns = excess_returns[excess_returns < 0]
    return excess_returns.mean() / downside_returns.std()

def calculate_drawdown(returns, maximum_dd=True, percentile=0.05):
    cumulative_returns = (1+returns).cum_prod()
    peak = cumulative_returns.cum_max()
    drawdown = (cumulative_returns - peak) / peak
    if maximum_dd: 
        return drawdown.min()
    else:
        return drawdown.quantile(percentile)

# Market regime
def calculate_ma_market_regime(returns, ma_window=200, threshold=0.0):
    cumulative_returns = (1+returns).cumprod()
    ma = cumulative_returns.rolling(window=ma_window).mean()
    return returns.where(cumulative_returns > ma + threshold, 1).where(cumulative_returns < ma - threshold, -1).fill_null(0)

# Gets tickers from pl.DataFrame [date, ticker, ticker]
def get_df_tickers(data):
    tickers = [col for col in data.columns if col not in ['date']]
    return tickers

def calculate_analysis(data, corr_window=30, ma_window=200, threshold=0.0, risk_free_rate=0.0, maximum_dd=True, percentile=0.05):
    # Calculates metrics for each ticker
    metrics = {}

    # Iterates df columns getting returns and ticker name
    for ticker in data.columns:
        col_data = data[ticker]
        print(ticker, col_data)

    return metrics


def calculate_portfolio_roll_corr(data, tickers, corr_window=21):
    if corr_window < 2:
        raise ValueError("corr_window must be greater or equal to 2.")
    if data.is_empty() or "date" not in data.columns:
        raise ValueError("DataFrame must contain a 'date' column and at least one ticker column.")
    if not tickers:
        raise ValueError("Tickers DataFrame empty.")
    
    # Cleaning NaN/Nulls, keeps date where all assets have price data 
    prices = data.sort("date").select(
        ["date", *tickers]
    ).drop_nulls(subset=tickers)

    # Calculating percentage change between daily returns
    returns = prices.select(
        ["date"] + [
            pl.col(t).pct_change().alias(t)
            for t in tickers
        ]
    ).with_columns([
        pl.when(pl.col(t).is_finite())
        .then(pl.col(t))
        .otherwise(None)
        .alias(t)
        for t in tickers
    ]).drop_nulls(subset=tickers)

    rolling_correlations = [
        pl.rolling_corr(
            pl.col(asset_a), pl.col(asset_b),
            window_size=corr_window
        ).alias(f"corr_{asset_a}_{asset_b}")
        for asset_a, asset_b in combinations(tickers, 2)
    ]
    
    return returns.select(["date", *rolling_correlations])


# Uses assets_data to get the usable dates and 
def calculate_crisis_regime_vix(vix_data, vix_limit=30, vix_ticker="VIXCLS"):
    if vix_data is None:
        vix_df = pl.DataFrame()
        vix_df = load_data(vix_df, vix_ticker)
    else: vix_df = vix_data

    # Calculates regime vix >= vix_limit
    vix_regime = vix_df.with_columns(
        pl.when(pl.col(vix_ticker) >= vix_limit).then(1)
        .otherwise(0)
        .alias("vix_regime")
    )
    return vix_regime.select(["date"]+["vix_regime"])

def calculate_crisis_regime_spdd(sp_data, dd_limit=0.2, sp_ticker="^GSPC"):
    if sp_data is None:
        sp_df = pl.DataFrame()
        sp_df = load_data(sp_df, sp_ticker)
    else: sp_df = sp_data

    # Calculates rolling peaks and drawdown
    all_time_peak = sp_df.with_columns(
        all_time_peak=pl.col(sp_ticker).cum_max()
    )

    all_time_peak = all_time_peak.with_columns(
        drawdown=(pl.col("all_time_peak") - pl.col(sp_ticker)) / pl.col("all_time_peak") 
    )

    spdd_regime = all_time_peak.with_columns(
        pl.when(pl.col("drawdown") >= dd_limit).then(1)
        .otherwise(0)
        .alias("spdd_regime")
    )

    return spdd_regime.select(["date"]+["spdd_regime"])

def calculate_crisis_regime_dates(data, crisis_df, prior_len=63, after_len=63):
    if data is None:raise ValueError("No data")
    if crisis_df is None: raise ValueError("No crisis dates")
    if any(col not in crisis_df.columns for col in ["name", "date"]): raise ValueError(f"crisis dates missing columns")

    regime = data.sort("date")
    dates = (
        regime.select(pl.col("date").cast(pl.Date)).get_column("date")
        .to_list())
    if len(dates) != len(set(dates)): raise ValueError("Dates must have only one line for each date")

    flags = [0] * len(dates)
    events = crisis_df.select(
        "name", pl.col("date").cast(pl.Date)
    ).iter_rows(named=True)

    # Creates date zone [date - prior len : date + after len]
    for event in events:
        ev_date = event["date"]

        if ev_date < dates[0] or ev_date > dates[-1]:
            raise ValueError("Event date outside window period")
    
        ev_idx = bisect_left(dates, ev_date)
        in_idx = max(0, ev_idx - prior_len)
        en_idx = min(len(dates)-1, ev_idx+after_len)

        for idx in range(in_idx, en_idx+1):
            flags[idx] = 1
        regime = regime.with_columns(pl.Series("dt_regime", flags))

    return regime.select(["date"]+["dt_regime"])


def calc_crisis_delta(asset_df, corr_df, crises_regime_df, asset_tickers): # Calcula delta de cada tipo
    # crises = crises_df.columns[1]
    # if crises == "vix_regime": print("vix_regime")
    # if crises == "spdd_regime":   print("spdd_regime")
    # if crises == "dt_regime": print("dt_regime")

    frames = {
        "asset_df": asset_df,
        "corr_df": corr_df,
        "crisis_df": crises_regime_df
    }
    for name, frame in frames.items():
        if frame is None or frame.is_empty():
            raise ValueError(f"{name} empty.")
        if "date" not in frame.columns:
            raise ValueError(f'{name} needs column "date".')
    if not asset_tickers:
        raise ValueError("missing asset_tickers.")

    missing_tickers = [ ticker for ticker in asset_tickers
                       if ticker not in asset_df.columns]
    if missing_tickers: raise ValueError(f"Assets missing in asset_data: {missing_tickers}.")

    corr_cols = [col for col in corr_df.columns if col != "date"]
    if not corr_cols: raise ValueError("corr_df missing correlation columns.")

    regime_cols = [col for col in crises_regime_df.columns if col != "date"]
    if len(regime_cols) != 1:
        raise ValueError('crisis_regime must contain "date" and at least one other column')

    # Daily returns
    prices=(asset_df.sort("date").select(["date", *asset_tickers]).drop_nulls(subset=asset_tickers)
    )
    returns = prices.select(["date"] + [pl.col(ticker).pct_change().alias(ticker)
                                        for ticker in asset_tickers  ]
    ).with_columns([
        pl.when(pl.col(ticker).is_finite()).then(pl.col(ticker)).otherwise(None).alias(ticker)
        for ticker in asset_tickers
    ]).drop_nulls(subset=asset_tickers)

    portfolio_returns = returns.select("date", pl.mean_horizontal([
        pl.col(ticker) for ticker in asset_tickers
    ]).alias("portfolio_return"))

    correlations = corr_df.select(["date", *corr_cols]).with_columns(pl.col("date").cast(pl.Date))
    portfolio_returns = portfolio_returns.with_columns(pl.col("date").cast(pl.Date))
    regime = crises_regime_df.select(pl.col("date").cast(pl.Date),
                                     pl.col(regime_cols[0]).cast(pl.Int8).alias("is_crisis"))

    comparison = (correlations
                  .join(portfolio_returns, on="date", how="inner")
                  .join(regime, on="date", how="inner")
                  .filter(pl.col("is_crisis").is_in([0,1]))
                  )
    if comparison.is_empty():
        raise ValueError("No date in commun between data and regimes")

    metrics = corr_cols + ["portfolio_return"]
    grouped = comparison.group_by("is_crisis").agg(
        [pl.col(metric).mean().alias(metric) for metric in metrics]
    )
    values = {row["is_crisis"]: row for row in grouped.to_dicts()}

    if 0 not in values or 1 not in values:
        raise ValueError("Crisis without values")
    for metric in metrics:
        if values[0][metric] is None or values[1][metric] is None:
            raise ValueError(f'No valid values of "{metric}" on both regimes')

    return {
        "crise": {metric: values[1][metric] for metric in metrics},
        "normal": {metric: values[0][metric] for metric in metrics},
        "delta": {metric: values[1][metric] - values[0][metric] for metric in metrics}
    }






# Simulates portfolio returns based on return of calculate_portfolio_correlation, simulating drawdown account stop loss
def simulate_portfolio_account(portfolio_return, init_capital=100000.0, max_dd=0.9): 
    if portfolio_return.is_empty() or "portfolio_return" not in portfolio_return.columns:
        raise ValueError("DataFrame must contain a 'portfolio_return' column.")
    if init_capital <= 0:
        raise ValueError("Initial capital must be greater than 0.")
    if 0 >= max_dd >= 1:
        raise ValueError("Maximum drawdown must be between 0 and 1 (%).")

    equity = init_capital
    peak = init_capital
    stopped=False
    equity_values = []
    adjusted_returns = []
    drawdowns = []

    for period_return in portfolio_return["portfolio_return"].to_list():
        if stopped:
            adjusted_return = 0.0
        else:
            previous_equity = equity
            next_equity = equity * (1 + period_return)
            peak = max(peak, next_equity)
            stop_level = peak * (1-max_dd)

            # Assumes the portfolio can immediately identify and exit all positions at the same time,
            #without considering fills, slippage, etc.
            if next_equity < stop_level:
                equity = stop_level 
                adjusted_return = next_equity/previous_equity-1
                stopped=True
            else:
                adjusted_return = period_return
            equity = next_equity
        equity_values.append(equity)
        adjusted_returns.append(adjusted_return)
        drawdowns.append(equity/peak-1)

    return portfolio_return.with_columns(
        pl.Series("portfolio_return", adjusted_returns),
        pl.Series("cumulative_returns", equity_values),
        pl.Series("drawdown", drawdowns)
    )


"""
# Calculates moving covariances to optimize minimum variance and returns 
def calculate_portfolio_cov_and_return(data, tickers, equal_weighted=True, corr_window=21):
    if corr_window < 2:
        raise ValueError("corr_window must be greater or equal to 2.")
    if data.is_empty() or "date" not in data.columns:
        raise ValueError("DataFrame must contain a 'date' column and at least one ticker column.")
    if not tickers:
        raise ValueError("Tickers DataFrame empty.")

    
    # Keeps date where all assets have price data 
    prices = data.sort("date").select(
        ["date"] + tickers
    ).drop_nulls(subset=tickers)

    returns = prices.select(
        ["date"] + [
            pl.col(t).pct_change().alias(t)
            for t in tickers
        ]
    ).drop_nulls(subset=tickers)

    values = returns.select(tickers).to_numpy()
    asset_count = len(tickers)
    portfolio_returns = []

    for i, curr_ret in enumerate(values):
        if i < corr_window: # Equal weighting if there's not enough data for correlation calculation
            weights = np.full(asset_count, 1 / asset_count)
        else: # Calculates weights based on correlation matrix
            history = values[i-corr_window : i]
            covariance = np.atleast_2d(np.cov(history, rowvar=False))
            covariance += np.eye(asset_count) * 1e-12

            result = minimize(
                fun=lambda w: w @ covariance @ w,
                x0=np.full(asset_count, 1/asset_count),
                method='SLSQP',
                bounds=[(0.0, 1.0)] * asset_count,
                constraints=[{"type": "eq", "fun": lambda w: w.sum()-1.0}],
            )
            if not result.success:
                raise RuntimeError(f"Optimization failed: {result.message}")
            weights = result.x

        portfolio_returns.append(float(curr_ret @ weights))

    return returns.select("date").with_columns(
        pl.Series("portfolio_return", portfolio_returns)
    )




"""























