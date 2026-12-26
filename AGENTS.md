# Working in this repository

This is one research paper and the site that shows it. Nothing else belongs here.

- **`paper/` is generated.** Never edit it by hand. Edit
  `research/hold_to_term/templates/` and `meta.json`, then run `npm run build:paper`.
- **Never type a result into a template.** Use a `{{place}}`, which `build_paper.py`
  fills from `results.json`. An unknown place stops the build.
- **A change to a result or a claim adds a revision** at the top of `revisions` in
  `meta.json`, and raises `version` and `date`.
- **No advice, grades or forecasts.** Past frequencies, ranges and model prices only.
- **References marked † were not read in full.** Remove the mark only after reading.
- **Prices are not republished.** Fetched data stays in `research/hold_to_term/cache/`,
  which is not committed.
- **Terms and fees come from filings.** `terms.json` says where each band was read.
  `fees.json` links the filing behind each fee and is kept by hand.

The study runs in order: `pull_market.py`, `pull_contracts.py`, `make_terms.py`,
`study.py`, `figures.py`, `build_paper.py`.

## The site

- Plain TypeScript with no framework. `markdown.ts` reads the documents,
  `document.ts` and `repo.ts` draw them, `main.ts` routes by the part after `#`.
- It fetches only its own files: no outside fonts, scripts or trackers. The fonts are
  embedded. `build.mjs` and the Pages workflow both check this.
- Text goes through `textContent`, never `innerHTML`.
- Keep the page white, with bright accents that are neither red nor green. The street
  sign is the only green.

Run every command in the README before pushing. A push to `main` publishes.
