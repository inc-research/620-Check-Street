# SPDX-License-Identifier: MIT
"""Draws the paper's figures from results.json and paper/data/. Needs matplotlib.

Figure 4 also reads two daily price series from the uncommitted cache.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PAPER = HERE.parents[1] / "paper"
OUT = PAPER / "figures"
R = json.loads((HERE / "results.json").read_text())
BLUE, ORANGE, VIOLET, SKY = "#0b5cd5", "#e8710a", "#7b3fd0", "#0091c7"
INK, QUIET, GRID, PALE = "#111111", "#4a4a4a", "#e3e3e0", "#eef1f6"
plt.rcParams.update({
    # Outlines, not live text: a figure shown as an image cannot load the site's fonts.
    "svg.fonttype": "path", "svg.hashsalt": "620", "font.family": "sans-serif", "font.size": 12,
    "text.color": INK, "axes.labelcolor": QUIET, "xtick.color": QUIET, "ytick.color": QUIET,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
    "legend.frameon": False, "figure.facecolor": "white",
})


def canvas(title, height=4.6):
    fig, ax = plt.subplots(figsize=(9, height), layout="constrained")
    ax.set_title(title, loc="left", fontweight="bold", fontsize=13.5, pad=12)
    return fig, ax


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, metadata={"Date": None, "Creator": None})
    plt.close(fig)
    path = OUT / name
    path.write_text("\n".join(l.rstrip() for l in path.read_text().splitlines()) + "\n")


def every_term():
    d = pd.read_csv(PAPER / "data/every_12_month_term_since_1928.csv", parse_dates=["end"])
    fig, ax = canvas("The S&P 500 over every 12-month term, by the month the term ended")
    y = d.index_return * 100
    ax.axhspan(-10, 0, color="#fde6d2", lw=0)
    ax.fill_between(d.end, y.clip(lower=0), 0, color=BLUE, alpha=0.30, lw=0)
    ax.fill_between(d.end, y.clip(upper=0), 0, color=ORANGE, alpha=0.45, lw=0)
    ax.fill_between(d.end, y.clip(upper=-10), -10, color=ORANGE, lw=0)
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylabel("Price return over the term, %")
    ax.set_ylim(-75, y.max() + 5)
    ax.set_xlim(d.end.iloc[0], d.end.iloc[-1])
    ax.grid(axis="x", visible=False)
    ax.annotate("Shaded band: losses a first-10% buffer covers", (pd.Timestamp("1950-06-30"), -10), (pd.Timestamp("1950-06-30"), -55),
                color=INK, arrowprops=dict(arrowstyle="-", color=QUIET))
    ax.text(pd.Timestamp("1950-06-30"), -65, "Solid orange: losses past it", color=INK)
    save(fig, "1-every-12-month-term.svg")


def paid_and_claimed():
    c = R["cost"]["12"]
    names = list(c)[::-1]
    fig, ax = canvas("What a 12-month buffer cost and paid back, average of terms since 1990", 5)
    h = 0.34
    for i, n in enumerate(names):
        for off, key, col in ((h / 2 + 0.02, "premium", BLUE), (-h / 2 - 0.02, "claim", ORANGE)):
            v = c[n][key] * 100
            ax.barh(i + off, v, h, color=col, label={"premium": "Premium paid", "claim": "Claims received"}[key] if i == 0 else None)
            ax.text(v + 0.06, i + off, f"${v:.2f}", va="center", color=INK, fontsize=11)
    ax.set_yticks(range(len(names)), [f"{n[0].upper()}{n[1:]}" for n in names], color=INK)
    ax.set_xlabel("Per $100 insured")
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_color(INK)
    ax.legend(loc="upper right")
    save(fig, "2-premiums-and-claims.svg")


def caps():
    d = pd.DataFrame(R["contracts"])
    fig, ax = canvas("The cap each fund filed, against the cap the model gives", 5.2)
    ax.plot([2, 12], [2, 12], color=QUIET, lw=1, ls=(0, (4, 4)))
    ax.text(11.0, 11.35, "equal", color=QUIET, ha="right")
    groups = (("Full buffer, 12 months", ["MAXJ", "SMAX", "DMAX", "MMAX"], BLUE, "o"), ("2.5% to 15%, 3 months", ["DHDG"], ORANGE, "s"),
              ("First 5% or 7.5%, 3 months", ["FHDG"], VIOLET, "^"), ("About the first 13%, 3 months", ["SQMX"], SKY, "D"))
    for label, tickers, col, mark in groups:
        g = d[d.ticker.isin(tickers)]
        ax.scatter(g.cap * 100, g.model_cap * 100, s=70, color=col, marker=mark, edgecolor="white", linewidth=1.5, label=label, zorder=3)
    ax.set_xlabel("Cap filed with the SEC, %")
    ax.set_ylabel("Model cap, %")
    ax.set_xlim(2, 12)
    ax.set_ylim(2, 12)
    ax.legend(loc="upper left")
    save(fig, "3-filed-and-model-caps.svg")


def one_term():
    c = next(x for x in R["contracts"] if x["ticker"] == "FHDG" and x["start"] == "2025-02-24")
    fig, ax = canvas("One buffer from start to term: FHDG, February to May 2025")
    lines = []
    for name, col in (("SPY", ORANGE), ("FHDG", BLUE)):
        s = pd.read_csv(HERE / "cache" / f"{name}.csv", parse_dates=["date"]).set_index("date").close[c["struck"]:c["end"]]
        lines.append((s / s.iloc[0] - 1) * 100)
        ax.plot(lines[-1].index, lines[-1], color=col, lw=2.2)
    for s, label, col, up in ((lines[0], "Index fund (SPY)", ORANGE, -1), (lines[1], "FHDG", BLUE, 1)):
        low = s.idxmin()
        ax.scatter([low], [s.min()], color=col, s=60, zorder=4, edgecolor="white", linewidth=1.5)
        ax.annotate(f"{label}: {s.min():.1f}%".replace("-", "−"), (low, s.min()), (12, -4) if up < 0 else (-34, -4), textcoords="offset points",
                    ha="left" if up < 0 else "right", color=INK)
    ax.axhline(0, color=INK, lw=1)
    ax.set_ylabel("Change since the period began, %")
    ax.grid(axis="x", visible=False)
    end = lines[0].index[-1]
    ax.set_xlim(lines[0].index[0], end + pd.Timedelta(days=15))
    ax.annotate(f"At term\nSPY {lines[0].iloc[-1]:.1f}%\nFHDG {lines[1].iloc[-1]:.1f}%".replace("-", "−"), (end, -1), (6, -52), textcoords="offset points", color=INK)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator())
    save(fig, "4-one-term.svg")


def ladder():
    d = pd.read_csv(PAPER / "data/ladder_first_10.csv")
    d = d[d["index"] < 0.0]
    fig, ax = canvas("Years the index fell: one buffer held to term, and a ladder of twelve", 5)
    x = np.linspace(-45, 0, 200)
    ax.plot(x, np.minimum(x + 10, 0), color=ORANGE, lw=2.5, label="One buffer, held to term")
    ax.scatter(d["index"] * 100, d.ladder * 100, s=45, color=BLUE, edgecolor="white", linewidth=1, label="Ladder of twelve, one dot per year held", zorder=3)
    ax.plot(x, x, color=QUIET, lw=1, ls=(0, (4, 4)))
    ax.text(-30, -34.2, "index itself", color=QUIET)
    ax.set_xlabel("Index price return over the 12 months, %")
    ax.set_ylabel("Fund return before fees, %")
    ax.set_ylim(-46, 8)
    ax.legend(loc="upper left")
    save(fig, "5-ladder-and-term.svg")


if __name__ == "__main__":
    for draw in (every_term, paid_and_claimed, caps, one_term, ladder):
        draw()
