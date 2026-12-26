# SPDX-License-Identifier: MIT
"""The insurance terms of every fund on the site, as read from its filing. Writes terms.json.

Kept as a table a person can check. `read_in` says where the band was read: the
fund's own SEC filing, or a secondary source where the filing gives no number.
"""
import json
from pathlib import Path

SEC = "https://www.sec.gov/Archives/edgar/data/"
INNOVATOR = SEC + "1415726/000121390026021392/ea0276315-01_485bpos.htm"
FT_LADDER = SEC + "1667919/000144554625008542/ft-20250831.htm"
FT_QUARTER = SEC + "1667919/000144554626007158/ft-20260531.htm"
MAX = SEC + "1100663/000119312525291438/d38642d485bpos.htm"
TRANCHE = SEC + "1804196/000119312526299149/d114887d497.htm"
AB = SEC + "1496608/000091957426001950/cik0001496608_17828.htm"
HELO = "https://www.etfstream.com/articles/jp-morgan-debuts-laddered-overlay-etf-duo-in-europe"
JPM = "https://am.jpmorgan.com/us/en/asset-management/adv/products/jpmorgan-hedged-equity-laddered-overlay-etf-etf-shares-46654q724.md"
GUIDE = "https://www.alliancebernstein.com/content/dam/alliancebernstein/apac/au/au-pdfs/fund-literature/AB_InvestorGuide_Buffered_ETFs-AU.pdf"
BUFF = "https://innovatoretfs.com/pdf/oct_2024_featured_etfs.pdf"

# ticker, structure, start of cover, end of cover, months, index, where read, link, note
ROWS = [
    ("MAXJ", "term", 0, 1, 12, "S&P 500", "filing", MAX, "Renews each July"),
    ("SMAX", "term", 0, 1, 12, "S&P 500", "filing", MAX, "Renews each October"),
    ("DMAX", "term", 0, 1, 12, "S&P 500", "filing", MAX, "Renews each January"),
    ("MMAX", "term", 0, 1, 12, "S&P 500", "filing", MAX, "Renews each April"),
    ("SQMX", "term", 0, 0.1398, 3, "S&P 500", "filing", SEC + "1667919/000144554626009724/", "Cap held at 3%, buffer reset each quarter; the band shown began 21 December 2026"),
    ("DHDG", "term", 0.025, 0.15, 3, "S&P 500", "filing", FT_QUARTER, "Renews each quarter"),
    ("FHDG", "term", 0, 0.075, 3, "S&P 500", "filing", FT_QUARTER, "First 5% or 7.5%, set each quarter"),
    ("BALT", "term", 0, 0.20, 3, "S&P 500", "filing", SEC + "1415726/000121390026105647/ea0306431-28_497.htm", "Renews each quarter"),
    ("BUFC", "term", 0, 0.15, 3, "S&P 500", "filing", AB, "May leave the first 1% uncovered; can reset early"),
    ("BUFM", "term", 0, 0.10, 3, "S&P 500", "filing", AB, "May leave the first 1% uncovered; can reset early"),
    ("BUFI", "term", 0, 0.10, 3, "MSCI EAFE", "secondary", GUIDE, "Can reset early"),
    ("BUFR", "ladder", 0, 0.10, 12, "S&P 500", "filing", FT_LADDER, "Twelve funds"),
    ("BUFZ", "ladder", 0, 0.15, 12, "S&P 500", "filing", FT_LADDER, "Twelve funds"),
    ("BUFD", "ladder", 0.05, 0.30, 12, "S&P 500", "filing", FT_LADDER, "Twelve funds"),
    ("BUFX", "ladder", 0, 0.15, 12, "S&P 500", "filing", FT_LADDER, "About twice the gain, up to a cap"),
    ("BUFQ", "ladder", 0, 0.10, 12, "Nasdaq-100", "filing", FT_LADDER, "Twelve funds"),
    ("BUFY", "ladder", 0, 0.15, 12, "MSCI EAFE", "filing", FT_LADDER, ""),
    ("BUFF", "ladder", 0, 0.15, 12, "S&P 500", "secondary", BUFF, "Twelve funds"),
    ("CPSL", "ladder", 0, 1, 12, "S&P 500", "filing", SEC + "1579881/000110465925114873/tm2529445d1_485bpos.htm", "Twelve funds"),
    ("LADM", "ladder", 0, 0.15, 12, "S&P 500", "filing", SEC + "1616668/000089418926017811/ck0001616668-20260612.htm", "Up to twelve funds"),
    ("PSFF", "ladder", None, None, 12, "S&P 500", "not found", SEC + "1616668/000089418926013195/ck0001616668-20260427.htm", "A changing mix of three buffer types"),
    ("IVVM", "ladder", 0, 0.05, 3, "S&P 500", "filing", TRANCHE, "Three-month tranches, staggered"),
    ("IVVB", "ladder", 0.05, 0.20, 3, "S&P 500", "filing", TRANCHE, "Three-month tranches, staggered"),
    ("HELO", "ladder", 0.05, 0.20, 3, "S&P 500", "secondary", HELO, "Three hedges, a month apart"),
    ("HEQQ", "ladder", 0.05, 0.20, 3, "Nasdaq-100", "secondary", JPM, "Three hedges, a month apart"),
    ("HOLA", "ladder", None, None, 3, "MSCI EAFE", "not found", SEC + "1485894/000119312526071488/d160526d485bpos.htm", "Three hedges, a month apart"),
    ("SFLR", "floor", 0.10, 1, 12, "S&P 500", "filing", INNOVATOR, "A floor: losses past 10% are covered, with no lower limit"),
    ("QFLR", "floor", 0.10, 1, 12, "Nasdaq-100", "filing", INNOVATOR, "A floor, as SFLR"),
    ("RFLR", "floor", 0.10, 1, 12, "US small companies", "filing", INNOVATOR, "A floor, as SFLR"),
    ("FGSI", "none", None, None, None, "Own stock selection", "filing", SEC + "1517936/000144554626001606/ftetfiv-20251031.htm", "Sells calls for income; no stated cover"),
    ("DBMF", "none", None, None, None, "None", "filing", SEC + "1020425/000119312526196761/d44398d485bpos.htm", "Managed futures; not options-based"),
]
KEYS = ("ticker", "structure", "attach", "exhaust", "months", "index", "read_in", "url", "note")

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    registry = {t["ticker"] for t in json.loads((here.parents[1] / "tickers.json").read_text())["tickers"]}
    assert registry == {r[0] for r in ROWS} and len(ROWS) == len(registry)
    (here / "terms.json").write_text(json.dumps([dict(zip(KEYS, r)) for r in ROWS], indent=1) + "\n")
