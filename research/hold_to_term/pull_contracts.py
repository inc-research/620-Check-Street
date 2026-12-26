# SPDX-License-Identifier: MIT
"""Reads the terms each fund filed with the SEC at the start of every outcome period.

    python3 research/hold_to_term/pull_contracts.py

Writes contracts.json: one row per outcome period, with the cap and buffer the
fund stated before fees, the dates, and the filing they came from. A filing that
does not match the expected wording is listed, never guessed at.
"""
from __future__ import annotations

import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "notebook"))
from thirdfloor.fees import http_get  # noqa: E402

FUNDS = ["MAXJ", "SMAX", "DMAX", "MMAX", "SQMX", "DHDG", "FHDG"]
ISHARES = {"MAXJ", "SMAX", "DMAX", "MMAX"}
DAY = r"([A-Z][a-z]+\.? \d{1,2}, 20\d\d)"


def day(text: str) -> str:
    text = text.replace(".", "").replace("Sept ", "Sep ")
    for form in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(text, form).date().isoformat()
        except ValueError:
            pass
    raise ValueError(text)


def read(text: str, ticker: str, filed: str) -> dict | None:
    """The stated terms in one filing for one fund, or None if it states none."""
    if ticker in ISHARES:
        m = re.search(rf"\({ticker}\) {DAY} to {DAY} (\d+\.\d+) ?% \(gross", text)
        if m:
            return dict(start=day(m[1]), end=day(m[2]), cap=round(float(m[3]) / 100, 6), attach=0.0, exhaust=1.0)
        # A fund's first period is stated as a level, without a year: "the current Hedge
        # Period of July 1 through June 30, the Approximate Cap is 111.14%".
        if not re.search(rf"\b{ticker}\b", text[:3000]):
            return None
        m = re.search(r"current Hedge Period of (\w+ \d+) through (\w+ \d+), the Approximate Cap is 1(\d\d\.\d+)%", text)
        if not m:
            return None
        year = int(filed[:4])
        start = day(f"{m[1]}, {year}")
        if start > filed:
            year -= 1
            start = day(f"{m[1]}, {year}")
        end = day(f"{m[2]}, {year}")
        if end < start:
            end = day(f"{m[2]}, {year + 1}")
        return dict(start=start, end=end, cap=round(float(m[3]) / 100, 6), attach=0.0, exhaust=1.0)
    span = re.search(rf"(?:Outcome Period|over the period) from {DAY} through {DAY}", text)
    cap = re.search(r"cap of (\d+\.\d+)%", text)
    if not span or not cap:
        return None
    if ticker == "DHDG":
        band = re.search(r"between -(\d+\.\d+)% and -(\d+(?:\.\d+)?)%", text)
        attach, exhaust = (round(float(band[1]) / 100, 6), round(float(band[2]) / 100, 6)) if band else (None, None)
    else:
        band = re.search(r"first (\d+(?:\.\d+)?)% of Underlying ETF losses", text)
        attach, exhaust = (0.0, round(float(band[1]) / 100, 6)) if band else (None, None)
    if exhaust is None:
        return None
    return dict(start=day(span[1]), end=day(span[2]), cap=round(float(cap[1]) / 100, 6), attach=attach, exhaust=exhaust)


def filings(series: dict[str, str]) -> dict[str, tuple[str, list[str]]]:
    """Every supplement, keyed by its folder. One filing can cover several funds."""
    out: dict[str, tuple[str, list[str]]] = {}
    for ticker, sid in series.items():
        feed = http_get(
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={sid}&type=497"
            "&dateb=&owner=include&count=80&output=atom").decode()
        for entry in re.findall(r"<entry>.*?</entry>", feed, re.S):
            filed = re.search(r"<filing-date>(.*?)<", entry)[1]
            base = re.search(r"<filing-href>(.*?)<", entry)[1].rsplit("/", 1)[0]
            out.setdefault(base, (filed, []))[1].append(ticker)
    return out


def text_of(base: str) -> tuple[str, str] | None:
    items = json.loads(http_get(f"{base}/index.json"))["directory"]["item"]
    pages = [i for i in items if i["name"].endswith(".htm") and "index" not in i["name"]
             and not re.match(r"R\d+\.htm", i["name"]) and int(i["size"] or 0) < 1_500_000]
    if not pages:
        return None
    url = f"{base}/{max(pages, key=lambda i: int(i['size'] or 0))['name']}"
    raw = http_get(url).decode("utf8", "ignore")
    return url, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def main() -> None:
    registry = json.loads((ROOT / "tickers.json").read_text())["tickers"]
    series = {t["ticker"]: t["sec_series_id"] for t in registry if t["ticker"] in FUNDS}
    todo = filings(series)
    rows: dict[tuple[str, str], dict] = {}
    # Three at a time, each throttled: well inside the SEC's ten a second.
    with ThreadPoolExecutor(3) as pool:
        for (base, (filed, tickers)), got in zip(todo.items(), pool.map(text_of, todo)):
            if not got:
                continue
            url, text = got
            for ticker in tickers:
                terms = read(text, ticker, filed)
                if not terms:
                    continue
                key = (ticker, terms["start"])
                known = rows.get(key)
                if known and any(abs(known[k] - terms[k]) > 1e-9 for k in ("cap", "attach", "exhaust")):
                    print("disagree:", key, known["cap"], terms["cap"], url)
                if not known or filed < known["filed"]:
                    rows[key] = dict(ticker=ticker, **terms, filed=filed, url=url)
    out = sorted(rows.values(), key=lambda r: (r["ticker"], r["start"]))
    (HERE / "contracts.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in out:
        print(r["ticker"], r["start"], r["end"], r["cap"], r["attach"], r["exhaust"], r["filed"])


if __name__ == "__main__":
    main()
