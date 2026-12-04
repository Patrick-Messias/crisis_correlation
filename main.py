import polars as pl

from data import load_data
from plots import plot_lines
from analisys import get_df_tickers, calculate_portfolio_roll_corr, calculate_portfolio_cov_and_return, simulate_portfolio_account


"""
Do portfolio composing of assets that noramally have low correlation between them, giving the benefit of enhancing performance
keep this normal correlation during times of crisis or end up giving unrealistic expectations?

NULL HYPOTHESIS
H0: (Delta <= 0) Asset portfolio's correlation is not higher during periods of crisis than in normal periods. 
H1: (Delta > 0) Asset portfolio's correlation is higher in periods of crisis than in normal periods.

METRICS
portfolio = {}

- Delta = (correlation during crisis) - (correlation outside crisis)
- Ret   = (portfolio return during crisis) - (portfolio return outside crisis)

CRISIS DEFINITIONS
- (MAIN) Specific date crashes and crisis (ex: 2008, 2020) 
- Volatility = (VIX >= x=30)
- Drawdown = (SP500 <= (1-x=0.20) * SP500 peak)
- Drawdown and Volatility Regime = (Volatility and Drawdown)

TEST METHOD
- (crisis / normal period) comparative on each crisis
- Portfolio drawdown analisys on normal vs crisis periods
- Forbes-Rigobon

"""

tickers = ["AAPL", "MSFT", "GOOG", "VIXCLS"] # 
timeframe = "1d"
data = pl.DataFrame()

for tic in tickers:
    data = load_data(data, tic, price="close", output="price", timeframe=timeframe)

tickers = get_df_tickers(data)

corr = calculate_portfolio_roll_corr(data=data, tickers=tickers, corr_window=21)
print(corr)

# port_corr = calculate_portfolio_cov_and_return(data=data, tickers=tickers, equal_weighted=False, corr_window=21)
# port_acc_ret = simulate_portfolio_account(port_corr, init_capital=100000.0, max_dd=0.75)
# print(port_acc_ret)
# plot_lines(port_acc_ret, specific_column="cumulative_returns", crises=True, title="Portfolio Adjusted by Correlation Returns", ylabel="Acumulated Return (%)",)


""" TODO
XXX 1. Separate calculate correlation and returns for portfolio
XXX 2. Add method to calculate realistically portfolio's drawdown and stop loss
XXX 3. Work on FRED data func to 
4. Func to calculate delta (corr crise - corr normal) and (ret crisis - ret normal) NOTE do not compare to avg
5. Define multiple assets in different sectors and groups
6. Plot corr outside crises vs during crises
7. Plot moving corr with multiple windows
8. Plot individual assets returns, vol and corr during crises vs outside crises to check if one asset is driving the corr
9. Answer if correlation is higher during crises and if so, do they have a significant impact on portfolio performance

"""










