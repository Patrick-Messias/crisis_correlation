import os, polars as pl, yfinance as yf
from fredapi import Fred
fred = Fred(api_key=os.getenv("fred_api_key"))

timeframe_dict = {
    "1d": {"1d", "d1", "d", "daily", "day", "1 day"},
    "1w": {"1w", "w1", "w", "weekly", "week", "1 week"},
    "1m": {"1m", "m1", "m", "1mo", "monthly", "month", "1 month"},
}


def normalize_timeframe(timeframe: str) -> str:
    normalized = timeframe.strip().casefold()
    for canonical, aliases in timeframe_dict.items():
        if normalized == canonical or normalized in aliases:
            return canonical
    raise ValueError(f"Unsupported timeframe: {timeframe!r}")


def _apply_output(series, output):
    if output == "pct_change":
        return series.pct_change(fill_method=None).fillna(0)
    if output == "cumulative_return":
        returns = series.pct_change(fill_method=None).fillna(0)
        return ((1 + returns).cumprod() - 1) * 100
    if output != "price":
        raise ValueError(
            f"Unsupported output: {output!r}. "
            "Use 'price', 'pct_change', or 'cumulative_return'."
        )
    return series


def _to_polars_frame(series, ticker):
    observations = series.rename(ticker).rename_axis("date").reset_index()
    return pl.from_pandas(observations).with_columns(
        pl.col("date").cast(pl.Date),
        pl.col(ticker).cast(pl.Float64),
    )


def load_yf(ticker, price, timeframe, start, end, output="price", expected_tf={'1d': '1d', '1w': '1wk', '1m': '1mo'}):
    # Gets correct tf for this method
    tf = timeframe
    if timeframe in expected_tf:
        tf = expected_tf[timeframe]

    try:
        tic = yf.Ticker(ticker)
        df = tic.history(interval=tf, start=start, end=end, auto_adjust=True)
    except:
        return None
    if df.empty: return None

    price_col = None
    for col in df.columns: # Needs to check each column because of typo differences
        if col.lower() == price.lower():
            price_col = col
            break

    if price_col is None: return None

    series = _apply_output(df[price_col], output)
    return _to_polars_frame(series, ticker)

def load_fred(ticker, price, timeframe, start, end, output="price", expected_tf={'1d': 'd', '1w': 'w', '1m': 'm'}):
    # Gets correct tf for this method
    tf = timeframe
    if timeframe in expected_tf:
        tf = expected_tf[timeframe]

    try:
        series_data = fred.get_series(
            series_id=ticker,
            observation_start=start,
            observation_end=end,
            frequency=tf,
        )
    except:
        return None

    if series_data.empty:
        return None

    series_data = _apply_output(series_data, output)
    return _to_polars_frame(series_data, ticker)

met_list = [load_yf, load_fred]
def load_data(data: pl.DataFrame, ticker: str, price: str="close", timeframe="1d", start: str="2000-01-01", end: str=None, output: str="price"): # Returns df with each column a ticker and each line a price
    df = None
    timeframe = normalize_timeframe(timeframe)

    for met in met_list:
        if df is None: df = met(ticker, price, timeframe, start, end, output)

    if df is None:
        print("No data found for ticker:", ticker)
        return data

    if data.width == 0: # First asset
        data = df
    else:
        data = data.join(
            df,
            on="date",
            how="full",
            coalesce=True
        ).sort("date")

    return data



