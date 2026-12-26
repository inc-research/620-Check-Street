# C. Reproducing this paper

Every result in the text, tables and figures comes from one results file. The documents are generated from templates, and a check fails if a published page differs from what the results give.

## Steps

From the root of the [repository](https://github.com/inc-research/620-Check-Street):

```sh
pip install numpy pandas scipy matplotlib
python3 research/hold_to_term/pull_market.py      # prices, rates, volatility
python3 research/hold_to_term/pull_contracts.py   # terms filed with the SEC
python3 research/hold_to_term/make_terms.py       # each fund's band
python3 research/hold_to_term/study.py            # every calculation
python3 research/hold_to_term/figures.py
python3 research/hold_to_term/build_paper.py
```

## What is where

| File | Holds |
|---|---|
| `research/hold_to_term/insurance.py` | The formulas, with no data access |
| `research/hold_to_term/test/` | Tests against textbook option values, a two-million-path simulation and identities |
| `research/hold_to_term/study.py` | The study, in the order of the paper |
| `research/hold_to_term/results.json` | Every result |
| `research/hold_to_term/templates/` | The text, with places for numbers |
| `paper/` | What you are reading, generated |

## What will not match exactly

Daily prices are not republished, so a rerun fetches them again. The vendor revises prices occasionally and new days are added, so figures can move in the last digit. The bootstrap uses a fixed seed.

## How it was written

The analysis, text and site were drafted with Claude Code at the owner's direction, from a question raised in conversation with a registered investment adviser. The paper has not been peer reviewed.
