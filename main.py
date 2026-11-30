import polars as pl

from data import load_data
from plots import plot_lines
from analisys import calculate_analysis, calculate_portfolio_correlation, simulate_portfolio_account




tickers = ["AAPL", "MSFT", "GOOG"]
timeframe = "1d"
data = pl.DataFrame()

for tic in tickers:
    data = load_data(data, tic, price="close", output="cumulative_return")

#print(data.fill_null(0))
#plot_lines(data, crises=True, title="Retorno percentual cumulativo", ylabel="Retorno acumulado (%)",)

#metrics = calculate_analysis(data, corr_window=30, ma_window=200, threshold=0.0, risk_free_rate=0.0, maximum_dd=True, percentile=0.05)

port_corr_adj_ret = calculate_portfolio_correlation(data, equal_weighted=False, corr_window=21)

port_acc_ret = simulate_portfolio_account(port_corr_adj_ret)
print(port_acc_ret)
plot_lines(port_acc_ret, crises=True, title="Portfolio Adjusted by Correlation Returns", ylabel="Acumulated Return (%)",)


