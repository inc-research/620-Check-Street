# SPDX-License-Identifier: MIT
"""Works out every number in the paper and writes results.json and paper/data/.

    python3 research/hold_to_term/pull_market.py      # prices and rates, not committed
    python3 research/hold_to_term/pull_contracts.py   # terms filed with the SEC
    python3 research/hold_to_term/study.py

Returns are price returns, without dividends, because that is what the funds'
options pay on. Dividends come in as something the buyer gives up.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar

import insurance as ins

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
OUT = HERE.parents[1] / "paper" / "data"
SEED, DRAWS = 620, 4000

BANDS = {
    "first 10%": (0.00, 0.10),
    "first 15%": (0.00, 0.15),
    "first 20%": (0.00, 0.20),
    "5% to 20%": (0.05, 0.20),
    "5% to 30%": (0.05, 0.30),
    "all losses": (0.00, 1.00),
}
TERMS = {3: "3 months", 12: "12 months"}
SINCE = {"1928": "1927-12-01", "1950": "1949-12-01", "1990": "1989-12-01"}
FEES = {"first 10%": 0.0095, "5% to 30%": 0.0095, "all losses": 0.0050}
ERAS = {"1928 to 1949": ("1927-12-01", "1949-11-30"), "1950 to 1989": ("1949-12-01", "1989-11-30"),
        "1990 to 2026": ("1989-12-01", "2099-01-01")}


def prices(name: str) -> pd.DataFrame:
    return pd.read_csv(CACHE / f"{name}.csv", parse_dates=["date"]).set_index("date")


def fred(name: str) -> pd.Series:
    return pd.read_csv(CACHE / f"{name}.csv", parse_dates=[0], index_col=0).iloc[:, 0].dropna()


def at(series: pd.Series, day) -> float:
    return float(series[:day].iloc[-1])


def interval(x, months: int) -> list[float]:
    """90% range from resampled blocks of three terms' length."""
    draws = ins.stationary_bootstrap_mean(x, 3 * months, DRAWS, SEED)
    return [float(v) for v in np.percentile(draws, [5, 95])]


# --- 1. how often each buffer pays ---------------------------------------------------


def triggers(w: pd.DataFrame, months: int) -> dict:
    out = {}
    for name, (a, b) in BANDS.items():
        pay = ins.claim(w.ret, a, b)
        hit = pay > 0
        row = {
            "terms": len(w), "paid": float(hit.mean()), "paid_range": interval(hit, months),
            "used_up": float((w.ret < -b).mean()) if b < 1 else 0.0,
            "claim": float(pay.mean()), "claim_range": interval(pay, months),
            "claim_when_paid": float(pay[hit].mean()),
            "eras": {},
            "since": {y: {"paid": float((ins.claim(w[w.start >= d].ret, a, b) > 0).mean()),
                          "used_up": float((w[w.start >= d].ret < -b).mean()) if b < 1 else 0.0,
                          "claim": float(ins.claim(w[w.start >= d].ret, a, b).mean())} for y, d in SINCE.items()},
        }
        for era, (lo, hi) in ERAS.items():
            e = w[(w.start >= lo) & (w.start <= hi)]
            p = ins.claim(e.ret, a, b)
            row["eras"][era] = {"terms": len(e), "paid": float((p > 0).mean()), "claim": float(p.mean())}
        out[name] = row
    return out


def scares(w: pd.DataFrame) -> dict:
    """Terms where the index was down a lot on the way, and where they ended."""
    out = {}
    for depth in (0.05, 0.10, 0.20):
        fell = w[w.low < -depth]
        out[f"{depth:.0%}"] = {
            "share_of_terms": len(fell) / len(w),
            "ended_above_start": float((fell.ret >= 0).mean()),
            "ended_down_by_less": float(((fell.ret < 0) & (fell.ret >= -depth)).mean()),
            "ended_down_by_more": float((fell.ret < -depth).mean()),
        }
    return out


def episodes(w: pd.DataFrame, recession: pd.Series, bills: pd.Series) -> list[dict]:
    """Runs of 12-month terms that ended down more than 10%, grouped so that no two groups share a day."""
    bad = w[w.ret < -0.10]
    groups, last = [], None
    for i in bad.index:
        if last is None or i - last > 12:
            groups.append([])
        groups[-1].append(i)
        last = i
    out = []
    for g in groups:
        rows = w.loc[g]
        worst = rows.loc[rows.ret.idxmin()]
        span = recession[rows.start.min():rows.end.max()]
        out.append({
            "first_term_began": str(rows.start.min().date()), "last_term_ended": str(rows.end.max().date()),
            "terms": len(rows), "worst": float(worst.ret), "worst_start": str(worst.start.date()),
            "worst_end": str(worst.end.date()), "recession": bool(span.max() > 0),
            # How far three-month bill rates climbed, from a year before the first term to their highest in it.
            "bill_rise": float(bills[rows.start.min():rows.end.max()].max() - at(bills, rows.start.min() - pd.DateOffset(years=1)))
            if rows.start.min() - pd.DateOffset(years=1) >= bills.index[0] else None,
            "past_15": int((rows.ret < -0.15).sum()), "past_30": int((rows.ret < -0.30).sum()),
        })
    return out


# --- 2. what it cost ------------------------------------------------------------------


class Market:
    """Everything needed to price a buffer on a given day, from published series."""

    def __init__(self) -> None:
        self.vix, self.vix3 = fred("VIXCLS") / 100, fred("VXVCLS") / 100
        self.r3, self.r12 = fred("DGS3MO") / 100, fred("DGS1") / 100
        self.index = prices("GSPC").close
        total = prices("SP500TR").close
        # Dividends over the past year: what total return added to price return.
        both = pd.concat([total, self.index], axis=1, keys=["t", "p"], sort=True).dropna()
        ratio = both.t / both.p
        self.yield_ = (ratio / ratio.shift(252) - 1).dropna()
        self.mean_var = float((self.vix**2).mean())
        pair = pd.concat([self.vix, self.vix3], axis=1).dropna().to_numpy()

        def miss(k):
            return float(((ins.term_level(pair[:, 0], 0.25, self.mean_var, k) - pair[:, 1]) ** 2).mean())

        self.kappa = float(minimize_scalar(miss, bounds=(0.2, 15), method="bounded").x)
        self.kappa_miss = math.sqrt(miss(self.kappa))

    def level(self, day, t: float) -> float:
        """The volatility index for a term. The 3-month index where it exists, else built from the VIX."""
        if pd.Timestamp(day) >= self.vix3.index[0]:
            near = at(self.vix3, day)
        else:
            near = float(ins.term_level(at(self.vix, day), 0.25, self.mean_var, self.kappa))
        if t < 0.5:
            return near

        def weight(h):
            return (1 - math.exp(-self.kappa * h)) / (self.kappa * h)

        return math.sqrt(self.mean_var + (near**2 - self.mean_var) * weight(t) / weight(0.25))

    def inputs(self, day, t: float) -> dict:
        return {"level": self.level(day, t), "r": at(self.r12 if t > 0.5 else self.r3, day), "q": at(self.yield_, day)}


def fit(contracts: list[dict]) -> tuple[float, float, float]:
    """The two settings that bring the model's caps closest to the caps the funds filed."""
    def miss(p):
        return float(np.mean([(min(model_cap(c, *p), 0.3) - c["cap"]) ** 2 / c["t"] for c in contracts]))

    best = minimize(miss, [0.85, 0.02], method="Nelder-Mead", options={"maxiter": 60, "xatol": 1e-4})
    return float(best.x[0]), float(best.x[1]), math.sqrt(best.fun)


def model_cap(c: dict, atm: float, skew: float) -> float:
    return ins.fair_cap(c["level"], c["attach"], c["exhaust"], c["t"], c["r"], c["q"], atm, skew)


def load_contracts(m: Market) -> list[dict]:
    rows = json.loads((HERE / "contracts.json").read_text())
    for c in rows:
        # Options are struck on the last close before the period starts.
        day = m.index[: pd.Timestamp(c["start"]) - pd.Timedelta(days=1)].index[-1]
        c["struck"] = str(day.date())
        c["t"] = (pd.Timestamp(c["end"]) - day).days / 365
        c.update(m.inputs(day, c["t"]))
    return rows


def validate(contracts: list[dict]) -> dict:
    atm, skew, _ = fit(contracts)
    err = np.array([model_cap(c, atm, skew) - c["cap"] for c in contracts])
    short = np.array([c["t"] < 0.5 for c in contracts])
    early = [c for c in contracts if c["start"] < "2026"]
    late = [c for c in contracts if c["start"] >= "2026"]
    a2, s2, _ = fit(early)
    unseen = np.array([model_cap(c, a2, s2) - c["cap"] for c in late])
    for c, e in zip(contracts, err):
        c["model_cap"] = float(c["cap"] + e)
    return {
        "atm_ratio": atm, "skew": skew, "contracts": len(contracts),
        "miss_3m": float(np.abs(err[short]).mean()), "miss_12m": float(np.abs(err[~short]).mean()),
        "bias_12m": float(err[~short].mean()),
        "fitted_before_2026": {"atm_ratio": a2, "skew": s2, "contracts": len(early)},
        "unseen_2026": {"contracts": len(late), "miss": float(np.abs(unseen).mean())},
    }


def premiums(w: pd.DataFrame, months: int, m: Market, atm: float, skew: float) -> tuple[dict, list[dict]]:
    """Premium paid at the start against claim received at the end, term by term from 1990."""
    w = w[w.start >= "1990-01-31"]
    ins_in = [m.inputs(d, months / 12) for d in w.start]
    rows = [{"start": str(a.date()), "end": str(b.date()), "index_return": round(float(r), 6),
             "lowest_on_the_way": round(float(lo), 6), "volatility_level": round(i["level"], 6)}
            for a, b, r, lo, i in zip(w.start, w.end, w.ret, w.low, ins_in)]
    out = {}
    for name, (a, b) in BANDS.items():
        paid = np.array([float(ins.premium(i["level"], a, b, months / 12, i["r"], i["q"], atm, skew)) for i in ins_in])
        # Carried to the end of the term, so both are money on the same day.
        cost = paid * np.exp([i["r"] * months / 12 for i in ins_in])
        got = ins.claim(w.ret, a, b)
        rng = np.random.default_rng(SEED)
        both = _paired_ratio(got, cost, 3 * months, rng)
        out[name] = {
            "terms": len(w), "premium": float(cost.mean()), "claim": float(got.mean()),
            "back_per_dollar": float(got.mean() / cost.mean()),
            "back_range": [float(v) for v in np.percentile(both, [5, 95])],
            "net": float((cost - got).mean()), "net_range": interval(cost - got, months),
            "cheapest": float(paid.min()), "dearest": float(paid.max()),
        }
        for row, p, g in zip(rows, paid, got):
            row[f"premium {name}"] = round(float(p), 6)
            row[f"claim {name}"] = round(float(g), 6)
    return out, rows


def _paired_ratio(a, b, block, rng) -> np.ndarray:
    n, out = len(a), np.empty(DRAWS)
    for d in range(DRAWS):
        new = rng.random(n) < 1 / block
        new[0] = True
        first = np.maximum.accumulate(np.where(new, np.arange(n), 0))
        pick = (rng.integers(0, n, n)[first] + np.arange(n) - first) % n
        out[d] = a[pick].mean() / b[pick].mean()
    return out


def today(m: Market, atm: float, skew: float, claims: dict) -> dict:
    day = min(m.vix3.index[-1], m.index.index[-1])
    out = {"as_of": str(day.date()), "bands": {}}
    for months in TERMS:
        t = months / 12
        i = m.inputs(day, t)
        out[f"inputs_{months}"] = i
        for name, (a, b) in BANDS.items():
            p = float(ins.premium(i["level"], a, b, t, i["r"], i["q"], atm, skew))
            spread = [float(ins.premium(i["level"] * k, a, b, t, i["r"], i["q"], atm, s))
                      for k in (0.9, 1.1) for s in (0.5 * skew, 1.5 * skew)]
            past = claims[months][name]
            out["bands"].setdefault(name, {})[str(months)] = {
                "premium": p, "per_year": p * 12 / months, "low": min(spread), "high": max(spread),
                "cap": ins.fair_cap(i["level"], a, b, t, i["r"], i["q"], atm, skew),
                "back_since": {y: v["claim"] / (p * math.exp(i["r"] * t)) for y, v in past["since"].items()},
            }
    return out


def price_list(m: Market, atm: float, skew: float, w: dict) -> list[dict]:
    """The model price of each fund's own cover today, beside what that cover has paid on average.

    Only funds on the S&P 500 are priced: the volatility indexes are of that index.
    """
    day = min(m.vix3.index[-1], m.index.index[-1])
    out = []
    for f in json.loads((HERE / "terms.json").read_text()):
        paid = sorted((HERE.parents[1] / "data" / "_fees" / f["ticker"]).glob("*.json"))[-1]
        row = {**f, "fund_fee": _find(json.loads(paid.read_text()), "net")}
        if f["index"] == "S&P 500" and f["attach"] is not None:
            t = f["months"] / 12
            i = m.inputs(day, t)
            p = float(ins.premium(i["level"], f["attach"], f["exhaust"], t, i["r"], i["q"], atm, skew))
            x = w[f["months"]]
            row.update(price=p, price_per_year=p / t)
            for y, d in SINCE.items():
                pay = ins.claim(x[x.start >= d].ret, f["attach"], f["exhaust"])
                row[f"paid_share_{y}"] = float((pay > 0).mean())
                row[f"claim_{y}"] = float(pay.mean())
                row[f"back_{y}"] = float(pay.mean() / (p * math.exp(i["r"] * t)))
        out.append(row)
    return out


def _find(node, key):
    if isinstance(node, dict):
        if key in node:
            return node[key]
        node = list(node.values())
    if isinstance(node, list):
        for v in node:
            got = _find(v, key)
            if got is not None:
                return got
    return None


# --- 3. what the matured contracts did --------------------------------------------------


def scorecard(contracts: list[dict]) -> dict:
    spy = prices("SPY")
    last = spy.index[-1]
    done = []
    for c in contracts:
        end = pd.Timestamp(c["end"])
        c["matured"] = bool(end <= last)
        if not c["matured"]:
            continue
        ret = at(spy.close, end) / at(spy.close, c["struck"]) - 1
        c["index_return"] = ret
        c["claim"] = float(ins.claim(ret, c["attach"], c["exhaust"]))
        c["gain_given_up"] = max(ret - c["cap"], 0.0)
        c["dividends_given_up"] = float(spy.dividend[pd.Timestamp(c["struck"]) + pd.Timedelta(days=1): end].sum()) / at(spy.close, c["struck"])
        c["stated_outcome"] = float(ins.outcome(ret, c["attach"], c["exhaust"], c["cap"]))
        path = spy.close[c["struck"]:end] / at(spy.close, c["struck"]) - 1
        c["lowest_on_the_way"] = float(path.min())
        own = prices(c["ticker"])
        if own.index[0] <= pd.Timestamp(c["struck"]):
            c["fund_return"] = at(own.close + 0, end) / at(own.close, c["struck"]) - 1 + float(
                own.dividend[pd.Timestamp(c["struck"]) + pd.Timedelta(days=1): end].sum()) / at(own.close, c["struck"])
            c["fund_low"] = float((own.close[c["struck"]:end] / at(own.close, c["struck"]) - 1).min())
        done.append(c)
    seen = [c for c in done if "fund_return" in c]
    gap = np.array([c["fund_return"] - c["stated_outcome"] for c in seen])
    year = np.array([c["t"] for c in seen])
    return {
        "matured": len(done), "paid": sum(c["claim"] > 0 for c in done), "capped": sum(c["gain_given_up"] > 0 for c in done),
        "claims_total": float(sum(c["claim"] for c in done)), "gains_total": float(sum(c["gain_given_up"] for c in done)),
        "dividends_total": float(sum(c["dividends_given_up"] for c in done)),
        "with_price": len(seen), "gap_mean": float(gap.mean()), "gap_worst": float(np.abs(gap).max()),
        "gap_per_year": float(gap.sum() / year.sum()),
        "fell_5_on_the_way": sum(c["lowest_on_the_way"] < -0.05 for c in done),
        "fell_5_and_paid": sum(c["lowest_on_the_way"] < -0.05 and c["claim"] > 0 for c in done),
    }


# --- 4. holding to term -----------------------------------------------------------------


def recognised(m: Market, atm: float, skew: float) -> list[dict]:
    """How much of a claim shows in the price before the term ends, for a first-10% buffer."""
    day = m.vix3.index[-1]
    i = m.inputs(day, 1.0)
    band = BANDS["first 10%"]
    cap = ins.fair_cap(i["level"], *band, 1.0, i["r"], i["q"], atm, skew)
    rows = []
    for fall in (0.05, 0.10, 0.20):
        for left in (9, 6, 3, 1, 0):
            t = left / 12
            v = ins.fund_value(1 - fall, t, *band, cap, i["level"], i["r"], i["q"], atm, skew)
            rows.append({"index_fall": fall, "months_left": left, "fund": v - 1,
                         "showing": (v - 1 + fall) / float(ins.claim(-fall, *band))})
    return rows


def part_way(w: pd.DataFrame, index: pd.Series) -> dict:
    """Someone who buys a 12-month fund at its midpoint: how far the index sits above where cover starts."""
    mid = np.array([at(index, a + pd.DateOffset(months=6)) / at(index, a) - 1 for a in w.start])
    above = mid > 0
    return {"index_above_start": float(above.mean()), "median_gap_when_above": float(np.median(mid[above] / (1 + mid[above]))),
            "gap_over_10": float((mid / (1 + mid) > 0.10).mean())}


def ladder(m: Market, atm: float, skew: float, name: str, w: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Twelve one-year buffers, one renewing each month, held in equal parts.

    Every rung is marked each month at that month's volatility and rates. The caps
    are the model's fair caps, and no fee is taken, so the only difference from a
    single buffer held to term is the ladder itself.
    """
    a, b = BANDS[name]
    days = [d for d in list(w.start) + list(w.end[-12:]) if d >= pd.Timestamp("1990-01-31")]
    px = np.array([at(m.index, d) for d in days])
    near = [m.inputs(d, 1.0) for d in days]
    caps = [ins.fair_cap(i["level"], a, b, 1.0, i["r"], i["q"], atm, skew) for i in near]
    value = np.full((len(days), len(days)), np.nan)  # value[s, d]: rung struck at s, marked at d
    for s in range(len(days)):
        for d in range(s, min(s + 13, len(days))):
            left = (12 - (d - s)) / 12
            i = near[d]
            level = m.level(days[d], max(left, 0.25))
            value[s, d] = ins.fund_value(px[d] / px[s], left, a, b, caps[s], level, i["r"], i["q"], atm, skew)
    steps = []
    for d in range(12, len(days)):
        live = [s for s in range(d - 12, d)]
        steps.append(np.mean([value[s, d] / value[s, d - 1] - 1 for s in live]))
    monthly = pd.Series(steps, index=days[12:])
    rows = []
    for start in range(12, len(days) - 12):
        ret = px[start + 12] / px[start] - 1
        # steps[k] is the month ending at days[12 + k], so the year after `start` is steps[start-11 : start+1].
        lad = float(np.prod(1 + np.array(steps[start - 11: start + 1])) - 1)
        rows.append({"start": days[start], "index": ret, "ladder": lad,
                     "single": float(ins.outcome(ret, a, b, caps[start])), "cap": caps[start]})
    return monthly, pd.DataFrame(rows)


def compare(rows: pd.DataFrame, name: str) -> dict:
    a, b = BANDS[name]
    down = rows[rows["index"] < -a - 0.02]
    owed = ins.claim(down["index"], a, b)
    return {
        "terms": len(rows), "down_terms": len(down),
        "single_absorbs": float((down["single"] - down["index"]).sum() / owed.sum()),
        "ladder_absorbs": float((down["ladder"] - down["index"]).sum() / owed.sum()),
        "ladder_worst": float(rows.ladder.min()), "single_worst": float(rows.single.min()), "index_worst": float(rows["index"].min()),
        "ladder_mean": float(rows.ladder.mean()), "single_mean": float(rows.single.mean()), "index_mean": float(rows["index"].mean()),
        "gap_low": float(np.percentile(down["ladder"] - down["single"], 10)),
        "gap_high": float(np.percentile(down["ladder"] - down["single"], 90)),
    }


def real_ladder(monthly: pd.Series, ticker: str, fee: float) -> dict:
    own = prices(ticker).close
    days = [d for d in monthly.index if d >= own.index[0] + pd.offsets.MonthEnd(1)]
    actual = pd.Series([at(own, d) for d in days], index=days).pct_change().dropna()
    model = monthly[actual.index] - fee / 12
    years = len(actual) / 12
    return {"ticker": ticker, "months": len(actual), "correlation": float(np.corrcoef(actual, model)[0, 1]),
            "actual_per_year": float((1 + actual).prod() ** (1 / years) - 1),
            "model_per_year": float((1 + model).prod() ** (1 / years) - 1)}


def holding_less(rows: pd.DataFrame, m: Market, fee: float) -> dict:
    """The other way to lose less: some of the money in the index, the rest in Treasury bills.

    The index share is set two ways, because the answer depends on it. One matches
    the average of the worst tenth of years. The other matches how far the fund
    moves with the index over all years. Dividends count, since a holder of the
    index keeps them. The fund pays its fee; the mix is charged nothing.
    """
    q = np.array([at(m.yield_, d + pd.DateOffset(months=12)) for d in rows.start])
    r = np.array([at(m.r12, d) for d in rows.start])
    index = (1 + rows["index"].to_numpy()) * (1 + q) - 1
    fund = rows["single"].to_numpy() - fee

    def worst(x):
        return float(np.sort(x)[: max(len(x) // 10, 1)].mean())

    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if worst(mid * index + (1 - mid) * r) < worst(fund) else (mid, hi)
    beta = float(np.cov(fund, index)[0, 1] / np.var(index, ddof=1))
    out = {"fee": fee, "fund_mean": float(fund.mean()), "fund_worst_tenth": worst(fund),
           "index_mean": float(index.mean()), "index_worst_tenth": worst(index)}
    for key, share in (("same_bad_years", lo), ("same_exposure", beta)):
        mix = share * index + (1 - share) * r
        out[key] = {"index_share": share, "mix_mean": float(mix.mean()), "mix_worst_tenth": worst(mix),
                    "difference": float((mix - fund).mean()), "difference_range": interval(mix - fund, 12)}
    return out


# --- all of it -------------------------------------------------------------------------


def write_csv(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, keys, lineterminator="\n")
        w.writeheader()
        w.writerows({k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in rows)


def main() -> None:
    m = Market()
    w = {n: ins.windows(m.index.index, m.index.to_numpy(), n) for n in TERMS}
    contracts = load_contracts(m)
    check = validate(contracts)
    atm, skew = check["atm_ratio"], check["skew"]

    freq = {n: triggers(w[n], n) for n in TERMS}
    events = episodes(w[12], fred("USREC"), fred("TB3MS"))
    cost = {}
    for n in TERMS:
        cost[n], rows = premiums(w[n], n, m, atm, skew)
        write_csv(f"terms_{n}_months.csv", rows)
    long = w[12].assign(start=w[12].start.astype(str), end=w[12].end.astype(str))
    write_csv("every_12_month_term_since_1928.csv",
              [{"start": r.start, "end": r.end, "index_return": r.ret, "lowest_on_the_way": r.low} for r in long.itertuples()])

    ladders, real, less = {}, [], {}
    for name, ticker in (("first 10%", "BUFR"), ("5% to 30%", "BUFD"), ("all losses", None)):
        monthly, rows = ladder(m, atm, skew, name, w[12])
        ladders[name] = compare(rows, name)
        less[name] = holding_less(rows, m, FEES[name])
        if ticker:
            real.append(real_ladder(monthly, ticker, FEES[name]))
        write_csv(f"ladder_{name.replace('%', '').replace(' ', '_')}.csv",
                  [{**r, "start": str(r["start"].date())} for r in rows.to_dict("records")])

    score = scorecard(contracts)
    results = {
        "data": {"first_day": str(m.index.index[0].date()), "last_day": str(m.index.index[-1].date()), "days": len(m.index),
                 "kappa": m.kappa, "kappa_miss": m.kappa_miss, "mean_vix": math.sqrt(m.mean_var)},
        "bands": BANDS, "frequency": freq, "scares": {n: scares(w[n]) for n in TERMS}, "episodes": events,
        "validation": check, "cost": cost, "today": today(m, atm, skew, freq), "scorecard": score, "price_list": (listed := price_list(m, atm, skew, w)),
        "recognised": recognised(m, atm, skew), "part_way": part_way(w[12], m.index),
        "ladder": ladders, "real_ladder": real, "holding_less": less, "contracts": contracts,
        "sensitivity": {f"{k:.1f}": {b: premiums(w[12], 12, _scaled(m, k), atm, skew)[0][b]["back_per_dollar"]
                                     for b in ("first 10%", "5% to 30%", "all losses")} for k in (0.8, 0.9, 1.1)},
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    write_csv("contracts.csv", [{k: c.get(k, "") for k in (
        "ticker", "start", "end", "attach", "exhaust", "cap", "model_cap", "matured", "index_return", "lowest_on_the_way",
        "claim", "gain_given_up", "dividends_given_up", "stated_outcome", "fund_return", "url")} for c in contracts])
    write_csv("episodes.csv", events)
    write_csv("price_list.csv", listed)


def _scaled(m: Market, k: float) -> Market:
    """The same market with every volatility level multiplied, for the sensitivity check."""
    import copy

    out = copy.copy(m)
    out.level = lambda day, t: k * m.level(day, t)
    return out


if __name__ == "__main__":
    main()
