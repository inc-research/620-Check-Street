# SPDX-License-Identifier: MIT
"""Fetches the market history the study reads, into a folder that is not committed.

    python3 research/hold_to_term/pull_market.py

Daily prices come from Yahoo and are not republished here (3F D-21). What the
study works out from them is. Rates, volatility indexes and recession months
come from FRED.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

CACHE = Path(__file__).resolve().parent / "cache"
AGENT = "Mozilla/5.0 (compatible; third-floor/0.1)"
PRICES = ["^GSPC", "^SP500TR", "SPY", "MAXJ", "SMAX", "DMAX", "MMAX", "SQMX", "DHDG", "FHDG", "BUFR", "BUFD"]
# FRED drops requests that carry an agent it does not know; the library default is accepted.
FRED_AGENT = "Python-urllib/3"
SERIES = ["VIXCLS", "VXVCLS", "DGS3MO", "DGS1", "TB3MS", "USREC"]
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def get(url: str, agent: str = AGENT) -> bytes:
    time.sleep(0.4)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": agent}), timeout=60) as r:
        return r.read()


def prices(symbol: str) -> str:
    now = int(time.time())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?period1=-1325635200&period2={now}&interval=1d&events=div%7Csplit")
    d = json.loads(get(url))["chart"]["result"][0]
    zone = d["meta"]["gmtoffset"]
    paid = {v["date"]: v["amount"] for v in d.get("events", {}).get("dividends", {}).values()}
    lines = ["date,close,dividend"]
    for t, c in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]):
        if c is not None:
            lines.append(f"{(EPOCH + timedelta(seconds=t + zone)).date()},{c:.6f},{paid.get(t, 0)}")
    if len(lines) < 50:
        raise SystemExit(f"{symbol}: only {len(lines)} rows came back")
    return "\n".join(lines) + "\n"


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    for symbol in PRICES:
        text = prices(symbol)
        (CACHE / f"{symbol.strip('^')}.csv").write_text(text)
        rows = text.splitlines()
        print(symbol, len(rows) - 1, rows[1][:10], rows[-1][:10])
    for name in SERIES:
        text = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={name}", FRED_AGENT).decode()
        if not text.startswith("observation_date"):
            raise SystemExit(f"{name}: not a FRED series")
        (CACHE / f"{name}.csv").write_text(text)
        print(name, text.splitlines()[-1])


if __name__ == "__main__":
    main()
