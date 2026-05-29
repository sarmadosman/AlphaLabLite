def fetch_transformation(data_source, series_A="fetch_transformation_data.csv"):
    # load a timeseries from the data CSV file
    # each row in the CSV file starts with a label followed by the data values
    f = open(series_A, "r")
    for line in f:
        if line.startswith(data_source):
            return [float(value) for value in line.strip().split(",")[1:]]


def simple_moving_average(window, series_A):
    # smooth a series by averaging values within a sliding window
    # leading values are None where there isn't enough history to compute the average
    series_B = []
    for i in range(len(series_A)):
        if i < window - 1:
            series_B.append(None)
        else:
            series_B.append(sum(series_A[i-window+1:i+1]) / window)
    return series_B


def exponential_moving_average(alpha, series_A):
    # smooth a series using exponentially weighted averaging
    # alpha controls how fast older values decay 
    # higher alpha -> more weight on recent values, lower alpha -> more smoothing
    series_B = [series_A[0]]
    for i in range(1, len(series_A)):
        series_B.append(alpha * series_A[i] + (1 - alpha) * series_B[i-1])
    return series_B


def rate_of_change(period, series_A):
    # measure momentum as the percentage change from `period` bars ago
    # leading values (t < period) are None
    series_B = []
    for i in range(len(series_A)):
        if i < period:
            series_B.append(None)
        else:
            series_B.append((series_A[i] - series_A[i-period]) / series_A[i-period])
    return series_B


def cross_above(series_A1, series_A2):
    # return 1.0 on bars where series_A1 crosses from below to above series_A2, 0.0 elsewhere
    series_B = []
    for i in range(len(series_A1)):
        if i == 0 or series_A1[i-1] is None or series_A2[i-1] is None or series_A1[i] is None or series_A2[i] is None:
            series_B.append(0.0)
        else:
            series_B.append(float((series_A1[i-1] < series_A2[i-1]) and (series_A1[i] > series_A2[i])))
    return series_B


def constant_series(k, series_A):
    # generate a flat series of value k with the same length as series_A
    series_B = [k] * len(series_A)
    return series_B


def portfolio_simulation(balance, price, entry, exit):
    # simulate a long-only strategy and return the portfolio value at each bar
    # buys one unit of asset on each entry signal, sells all units on each exit signal
    n = len(price)
    positions_held = 0
    portfolio = [0.0] * n
    for i in range(n):
        if exit[i] == 1:
            balance += positions_held * price[i]
        elif entry[i] == 1:
            positions_held += 1
            balance -= price[i]
        portfolio[i] = balance + positions_held * price[i]
    return portfolio
