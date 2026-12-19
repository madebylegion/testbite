"""Small statistics helpers used as the testbite example."""


def weighted_mean(xs, ws):
    return sum(x * w for x, w in zip(xs, ws)) / sum(ws)


def variance(xs, ddof=1):
    if len(xs) <= ddof:
        raise ValueError("need more values than ddof")
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - ddof)


def std(xs):
    return variance(xs, ddof=1) ** 0.5
