import matplotlib.pyplot as plt, polars as pl

# Plots lines (Expects polars df with "date" column and each other column a ticker)
def plot_lines(data: pl.DataFrame, specific_column: str, crises: bool=True, market_regimes: pl.DataFrame=None, title: str="", xlabel: str="Date", ylabel: str="Price"):
    plt.figure(figsize=(12, 6))

    if specific_column and specific_column in data.columns:
        plt.plot(data["date"].to_numpy(), data[specific_column].to_numpy(), label=specific_column)
    else:
        for col in data.columns:
            if col != "date":
                plt.plot(data["date"].to_numpy(), data[col].to_numpy(), label=col)

    # Vertical lines to mark important events (2008, Covid-19) 
    if crises:
        plt.axvline(x=pl.Series(["2008-09-15 00:00:00"]), color="red", linestyle="--", label="Lehman Brothers Collapse")
        plt.axvline(x=pl.Series(["2020-03-11 00:00:00"]), color="red", linestyle="--", label="Covid-19 Pandemic")

    # Plots squares to mark market regimes
    if market_regimes is not None and not market_regimes.is_empty(): # WIP
        pass

    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.show()
    

















































