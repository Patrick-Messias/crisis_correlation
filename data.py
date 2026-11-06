import polars as pl, yfinance as yf

def load_yf(ticker, price, timeframe, start, end):
    tic = yf.Ticker(ticker)
    df = tic.history(interval=timeframe, start=start, end=end, auto_adjust=True)
    if df.empty: return None

    price_col = None
    for col in df.columns: # Needs to check each column because of typo differences
        if col.lower() == price.lower():
            price_col = col
            break 
    if price_col is None: return None

    df = df[[price_col]].rename(columns={price_col: ticker})
    df = df.rename_axis("date").reset_index()

    return pl.from_pandas(df) if not df.empty else None

def load_fred(ticker, price, timeframe, start, end):
    df = None
    return df if not df.empty else None

met_list = [load_yf, load_fred]
def load_data(data: pl.DataFrame, ticker: str, price: str="close", timeframe="1d", start: str="2000-01-01", end: str=None): # Returns df with each column a ticker and each line a price
    df = None
    
    for met in met_list:
        if df is None: df = met(ticker, price, timeframe, start, end)

    if df is None:
        print("No data found for ticker:", ticker)
        return data

    if data.width == 0: # First asset
        data = df
    else:
        data = data.join(
            df,
            on="date",
            how="outer",
            coalesce=True
        ).sort("date")

    return data

tickers = ["AAPL", "MSFT", "GOOG"]
data = pl.DataFrame()

for tic in tickers:
    data = load_data(data, tic)

print(data.fill_null(0))




