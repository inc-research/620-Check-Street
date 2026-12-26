# 620 Check Street

**What is the insurance inside a buffer ETF worth, if you hold it to the end of
its term?**

This repository is a research paper. Read it here, starting from
[the abstract](paper/README.md), or on
[the site](https://inc-research.github.io/620-Check-Street/), which shows it the
way a code repository is shown, with documents in place of code.

| Folder | What it holds |
|---|---|
| [`paper/`](paper/README.md) | The paper: eight sections, three appendices, data and figures |
| [`research/hold_to_term/`](research/hold_to_term/) | The analysis, its results, and the text the paper is made from |
| [`site/`](site/) | The website |

To look up one fund, see the [price list](paper/appendix/a-price-list.md). To rerun
the analysis, see [Reproducing this paper](paper/appendix/c-reproducing.md).

The paper reports past frequencies and model prices. It is not advice and makes no
forecast. It has not been peer reviewed.

## Changing it

`paper/` is generated. Edit the text in `research/hold_to_term/templates/`, and the
file list, open questions and revisions in `research/hold_to_term/meta.json`. Then:

```sh
npm ci
npm run build:paper     # fill the text from results.json
npm run check:paper     # paper/ matches its results and text
npm run test:research   # the formulas; needs numpy, pandas and scipy
npm run typecheck && npm test
npm run build && npm run serve   # http://localhost:8080
```

A push to `main` runs these checks and publishes the site.

## Before this

Until version 1.1 this repository also held monthly reports on the same funds. They
remain in the history, up to commit
[`f819a54`](https://github.com/inc-research/620-Check-Street/tree/f819a549149be6d90dfe23dc2cb7f2c880294cda).

## Licence

Code under [MIT](LICENSE). The written paper, its figures and its data tables under
[CC BY 4.0](LICENSE-CONTENT).
