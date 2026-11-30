import polars as pl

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
    cumulative_returns = (1+returns).cumprod()
    peak = cumulative_returns.cummax()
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

# Rolling correlation between all tickers
def calculate_rolling_correlation(data, corr_window=30):
    return data.rolling(corr_window).corr()

def calculate_analysis(data, corr_window=30, ma_window=200, threshold=0.0, risk_free_rate=0.0, maximum_dd=True, percentile=0.05):
    # Calculates metrics for each ticker
    metrics = {}

    # Iterates df columns getting returns and ticker name
    for ticker in data.columns:
        col_data = data[ticker]
        print(ticker, col_data)

    return metrics

# Creates a portfolio with equal weights or adjusted by ATR of all tickers and calculates the rolling correlation of the portfolio with each ticker

def calculate_portfolio_correlation(data, equal_weighted=True, corr_window=30, price_input="close"): # data contains returns of all tickers 
    # Identifies data's tickers
    tickers = [col for col in data.columns if col not in ['date']]

    # Garantees ordering by date and calculates daily returns if price_input is "close"
    if "date" not in data.columns:
        raise ValueError("DataFrame must contain a 'date' column.")

    returns = data.sort("date").select(
        [pl.col("date")] + (
            [pl.col(t).pct_change().alias(t) for t in tickers] if price_input == "close" 
            else [pl.col(t) for t in tickers]
        )
    )

    returns = returns.with_columns(pl.col(pl.Float32, pl.Float64).replace({float("inf"): 0.0,
                                                                           float("-inf"): 0.0}))

    if equal_weighted: # Horizontal average between all tickers
        return returns.select([
            pl.col("date"),
            pl.mean_horizontal(tickers).alias("portfolio_return"),
        ])


    # Calculates moving volatility (std) of returns and applies shift to avoid look-ahead bias
    inv_vol_exprs = [
        (1.0 / pl.col(t).rolling_std(window_size=corr_window).shift(1)).alias(t)
        for t in tickers
    ]
    inv_vols = returns.select([pl.col("date")] + inv_vol_exprs)

    # Normalizes horizontal weights so that they sum up to 1
    row_sum = pl.sum_horizontal(tickers)
    weights = inv_vols.select(
        [pl.col("date")] + [(pl.col(t) / row_sum).alias(t) for t in tickers]
    )

    # Multiplies returns by weights to get the fictional portfolio return
    weighted_returns = returns.join(weights, on="date", suffix="_weight").select(
        [
            pl.col("date"),
            pl.sum_horizontal(
                [pl.col(t) * pl.col(f"{t}_weight") for t in tickers]
            ).alias("portfolio_return"),
        ]
    )

    return weighted_returns


# Simulates portfolio returns based on return of calculate_portfolio_correlation, simulating drawdown account stop loss
def simulate_portfolio_account(portfolio_return, max_dd=0.9): 
    if portfolio_return.is_empty() or "portfolio_return" not in portfolio_return.columns:
        raise ValueError("DataFrame must contain a 'portfolio_return' column.")

    cumulative_returns = (1 + portfolio_return["portfolio_return"]).cum_prod()
    drawdown = (cumulative_returns - cumulative_returns.cum_max()) / cumulative_returns.cum_max()

    # Zeroes all remaining returns after the drawdown exceeds the maximum allowed drawdown
    portfolio_return = portfolio_return.with_columns(
        pl.when(drawdown < -max_dd).then(0.0).otherwise(pl.col("portfolio_return")).alias("portfolio_return")
    )

    # Returns the modified portfolio return DataFrame
    return portfolio_return


























