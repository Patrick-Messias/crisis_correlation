import polars as pl

from data import load_data
from plots import plot_lines
from analisys import calculate_analysis, calculate_portfolio_correlation_and_return, simulate_portfolio_account




tickers = ["AAPL", "MSFT", "GOOG"]
timeframe = "1d"
data = pl.DataFrame()

for tic in tickers:
    data = load_data(data, tic, price="close", output="price", timeframe=timeframe)

#print(data.fill_null(0))
#plot_lines(data, crises=True, title="Retorno percentual cumulativo", ylabel="Retorno acumulado (%)",)

#metrics = calculate_analysis(data, corr_window=30, ma_window=200, threshold=0.0, risk_free_rate=0.0, maximum_dd=True, percentile=0.05)

port_corr, tickers = calculate_portfolio_correlation_and_return(data, equal_weighted=False, corr_window=21)

port_acc_ret = simulate_portfolio_account(port_corr, init_capital=100000.0, max_dd=0.75)
print(port_acc_ret)
plot_lines(port_acc_ret, specific_column="cumulative_returns", crises=True, title="Portfolio Adjusted by Correlation Returns", ylabel="Acumulated Return (%)",)


""" TODO
XXX 1. Separate calculate correlation and returns for portfolio
2. Add method to calculate realistically portfolio's drawdown and stop loss
3. Create simple presentation with multiple types of assets to prove hypotesis


"""










