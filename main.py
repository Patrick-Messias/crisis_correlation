import polars as pl

from data import load_data
from plots import plot_lines
from analisys import get_df_tickers, calculate_portfolio_roll_corr, calc_crisis_delta, calculate_crisis_regime_vix, calculate_crisis_regime_dates, calculate_crisis_regime_spdd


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

#tickers = ["AAPL", "MSFT", "GOOG", "VIXCLS"] # 
tickers = ["SPY", "EFA", "TLT", "IEF", "GLD", "DBC"]
timeframe = "1d"
data = pl.DataFrame()

vix_regime = calculate_crisis_regime_vix(None)
spdd_regime = calculate_crisis_regime_spdd(None)

for tic in tickers:
    data = load_data(data, tic, price="close", output="price", timeframe=timeframe)

crisis_df = pl.DataFrame({
    "name": ["lehman_brothers"], 
    "date": ["2008-09-15"] })
dt_regime = calculate_crisis_regime_dates(data, crisis_df)



tickers = get_df_tickers(data)
corr = calculate_portfolio_roll_corr(data=data, tickers=tickers, corr_window=21)
#plot_lines(corr, specific_column=None, crises=True, title="Rolling Correlations", ylabel="",)


result = calc_crisis_delta(
    asset_df=data,
    corr_df=corr,
    crises_regime_df=vix_regime,
    asset_tickers=tickers,
)
print(result["crise"])
print(result["normal"])


# port_corr = calculate_portfolio_cov_and_return(data=data, tickers=tickers, equal_weighted=False, corr_window=21)
# port_acc_ret = simulate_portfolio_account(port_corr, init_capital=100000.0, max_dd=0.75)
# print(port_acc_ret)
# plot_lines(port_acc_ret, specific_column="cumulative_returns", crises=True, title="Portfolio Adjusted by Correlation Returns", ylabel="Acumulated Return (%)",)


""" TODO
XXX Separate calculate correlation and returns for portfolio
XXX Add method to calculate realistically portfolio's drawdown and stop loss
XXX Work on FRED data func to 
XXX Create df with times of crisis to compared to
XXX Func to calculate delta (corr crise - corr normal) and (ret crisis - ret normal) NOTE do not compare to avg
 Define multiple assets in different sectors and groups
 Plot corr outside crises vs during crises
 Plot moving corr with multiple windows
 Plot individual assets returns, vol and corr during crises vs outside crises to check if one asset is driving the corr
 Answer if correlation is higher during crises and if so, do they have a significant impact on portfolio performance

"""










