# SPDX-License-Identifier: MIT
"""The arithmetic of the paper: what a buffer pays, how often, and what it costs.

Every function here is pure. Nothing reads a file, so the tests can check each
one against an identity or a hand-worked figure.

A buffer is described by two numbers, both losses as fractions of the starting
level. It starts paying at `attach` and stops at `exhaust`. The first 10% is
(0.00, 0.10); the 5% to 20% band is (0.05, 0.20); a full buffer is (0.00, 1.00).
In option terms it is a long put struck at 1-attach and a short put struck at
1-exhaust: a put spread.
"""
from __future__ import annotations

import math

import numpy as np

SQRT2 = math.sqrt(2.0)


def _cdf(x):
    return 0.5 * (1.0 + np.vectorize(math.erf, otypes=[float])(np.asarray(x, float) / SQRT2))


def claim(ret, attach, exhaust):
    """What the insurance pays at the end of the term, per $1 insured."""
    return np.clip(-np.asarray(ret, float) - attach, 0.0, exhaust - attach)


def put(k, t, sigma, r=0.0, q=0.0, s=1.0):
    """Black-Scholes-Merton European put."""
    k, sigma, s = np.asarray(k, float), np.asarray(sigma, float), np.asarray(s, float)
    if t <= 0:
        return np.maximum(k - s, 0.0)
    if np.all(k <= 0):
        return np.zeros(np.broadcast(k, sigma, s).shape)
    sd = sigma * math.sqrt(t)
    d1 = (np.log(s / k) + (r - q + 0.5 * sigma**2) * t) / sd
    return k * np.exp(-r * t) * _cdf(sd - d1) - s * np.exp(-q * t) * _cdf(-d1)


def call(k, t, sigma, r=0.0, q=0.0, s=1.0):
    """European call, by put-call parity."""
    return put(k, t, sigma, r, q, s) + np.asarray(s) * np.exp(-q * t) - np.asarray(k) * np.exp(-r * t)


def strike_vol(level, k, t, atm_ratio, skew):
    """Volatility for one strike.

    `level` is a VIX-style figure for the term. `atm_ratio` brings it down to the
    at-the-money level, since a VIX includes the dearer low strikes. `skew` is how
    many volatility points a strike gains for each 10% it sits below the start on
    a one-year term, growing as the term shortens by the square root of time.
    """
    slope = skew / math.sqrt(t)
    return np.maximum(atm_ratio * np.asarray(level, float) + slope * (1.0 - k) / 0.10, 0.04)


def premium(level, attach, exhaust, t, r, q, atm_ratio, skew):
    """Price today of the buffer, per $1 insured."""
    top, bottom = 1.0 - attach, 1.0 - exhaust
    price = put(top, t, strike_vol(level, top, t, atm_ratio, skew), r, q)
    if bottom > 0:
        price = price - put(bottom, t, strike_vol(level, bottom, t, atm_ratio, skew), r, q)
    return price


def term_level(vix, t, mean_var, kappa):
    """Carry a 30-day VIX out to a longer term.

    Variance is assumed to drift back to its long-run mean at speed `kappa`, so
    the average over the term is a weighted mix of today's and the mean.
    """
    v = np.asarray(vix, float) ** 2

    def weight(h):
        return (1.0 - math.exp(-kappa * h)) / (kappa * h)

    w = weight(t) / weight(30 / 365)
    return np.sqrt(mean_var + (v - mean_var) * w)


def fair_cap(level, attach, exhaust, t, r, q, atm_ratio, skew, fee=0.0):
    """The cap at which selling the upside exactly pays for the buffer.

    The buyer gives up the dividends, keeps the interest on them, and sells a
    call. Outcome fund at the start: zero-strike call, plus the put spread, minus
    the call at the cap, must cost $1 less the fee. Solved by bisection because a
    higher cap always makes the sold call cheaper.
    """
    budget = (1.0 - math.exp(-q * t)) - fee * t
    need = float(premium(level, attach, exhaust, t, r, q, atm_ratio, skew)) - budget

    def sold(c):
        return float(call(1.0 + c, t, strike_vol(level, 1.0 + c, t, atm_ratio, skew), r, q))

    if need <= 0:
        return math.inf
    lo, hi = 0.0, 1.0
    if sold(lo) < need:
        return 0.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sold(mid) > need else (lo, mid)
    return (lo + hi) / 2


def outcome(ret, attach, exhaust, cap):
    """What the fund returns at the end of its term, before fees."""
    r = np.asarray(ret, float)
    return np.minimum(r, cap) + claim(r, attach, exhaust)


def fund_value(s, left, attach, exhaust, cap, level, r, q, atm_ratio, skew):
    """Value part-way through, per $1 at the start, with `left` years to run.

    Strikes were fixed at the start. Volatility for each strike is read against
    where the index now stands, which is how a desk would mark it.
    """
    s = float(s)
    if left <= 0:
        return 1.0 + float(outcome(s - 1.0, attach, exhaust, cap))

    def vol(k):
        return strike_vol(level, k / s, left, atm_ratio, skew)

    v = s * math.exp(-q * left)
    v += float(put(1 - attach, left, vol(1 - attach), r, q, s))
    if exhaust < 1:
        v -= float(put(1 - exhaust, left, vol(1 - exhaust), r, q, s))
    if math.isfinite(cap):
        v -= float(call(1 + cap, left, vol(1 + cap), r, q, s))
    return v


def stationary_bootstrap_mean(x, block, draws, seed):
    """Means of resampled series, for a range that respects overlapping windows.

    Politis and Romano (1994): blocks start at random and have geometric length,
    averaging `block`, wrapping at the end.
    """
    x = np.asarray(x, float)
    n = len(x)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for d in range(draws):
        new = rng.random(n) < 1.0 / block
        new[0] = True
        starts = rng.integers(0, n, n)
        at = np.maximum.accumulate(np.where(new, np.arange(n), 0))
        out[d] = x[(starts[at] + np.arange(n) - at) % n].mean()
    return out


def windows(dates, close, months):
    """Every term of `months` starting at a month-end, held to its last day.

    Returns rows of (start date, end date, return at term, lowest level reached
    on the way as a return). Terms the data does not reach the end of are left out.
    """
    import pandas as pd

    s = pd.Series(np.asarray(close, float), index=pd.DatetimeIndex(dates)).sort_index()
    ends = s.groupby(s.index.to_period("M")).apply(lambda g: g.index[-1])
    # A final month that is still running has no month-end yet.
    if s.index[-1].to_period("M") == ends.index[-1] and s.index[-1] < _last_weekday(s.index[-1]):
        ends = ends.iloc[:-1]
    rows = []
    for i in range(len(ends) - months):
        a, b = ends.iloc[i], ends.iloc[i + months]
        path = s.loc[a:b] / s.loc[a] - 1.0
        rows.append((a, b, float(path.iloc[-1]), float(path.min())))
    return pd.DataFrame(rows, columns=["start", "end", "ret", "low"])


def _last_weekday(day):
    import pandas as pd

    end = day + pd.offsets.MonthEnd(0)
    while end.weekday() > 4:
        end -= pd.Timedelta(days=1)
    return end
