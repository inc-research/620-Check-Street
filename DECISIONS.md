# Third Floor — decisions

Every entry records the reasoning **and the condition that would reverse it**.
That second half is what lets the next agent — or you in six months — tell a
load-bearing decision from a coin flip, and it is why *reverses if: never* is a
meaningful thing to write down.

Amended by appending, never by editing in place. Third Floor's own decisions are
numbered **3F D-nn**. Inherited ones keep their original prefix, so an inherited
decision is visibly inherited and two numbering schemes cannot collide:
**SF-nn** is Second Floor (`floor_foundations/DECISIONS.md`), **FF D-nn** is
First Floor (`floor_foundations/export_fund_profiler/DECISIONS.md`), **INV-n**
are the family invariants (`floor_foundations/FAMILY_DOCTRINE.md` §2).

---

## 3F D-01 · EFA joins the anchor set, closing the EAFE gap

HOLA, BUFY and BUFI each name MSCI EAFE as the thing they measure themselves
against. No EAFE-tracking instrument was in `benchmark_anchors`, so all three
were computed against VOO alone — a comparison that does not match their claimed
exposure, and one which would have quietly misrepresented three of thirty-one
funds in exactly the way this app exists to catch.

These were never `default_no_named_benchmark` cases. A benchmark *is* named; it
simply was not fetched. Adding EFA takes the run from 34 instruments to 35,
comfortably inside the volume ceiling, and turns a missing comparison into a real
one.

EFA is the iShares MSCI EAFE ETF, not the index. It carries a fee and tracks with
some error, and the registry note says so rather than implying the fund is being
compared against the index its prospectus names.

*Reverses if:* an EAFE instrument with materially better fidelity becomes
fetchable, or these funds change the reference they name.

## 3F D-02 · INV-6 is amended in scope, not dropped

INV-6 as inherited reads: no network call after page load, and no secret in the
bundle. Third Floor's whole architecture is a page that reads a JSON archive
committed in its own repository, so the first half cannot hold as written.

The amendment is narrow and the reasoning behind INV-6 survives it intact. What
that invariant protects is the reader: nothing about them is disclosed to anyone,
and nothing the page does can be a channel for telling a third party who is
reading. A same-origin read of a file that was published before the reader
arrived discloses nothing that serving the page did not already disclose.

So: same-origin `fetch` of this site's own committed archive is permitted. No
third-party origin, no telemetry, no beacon, no socket, and still no secret —
a static site has nowhere to keep one, and anything the page can read a reader
can read.

The CI gate changes accordingly, from "no network primitive appears in the
bundle" to "no external origin appears in the bundle": `fetch(` is allowed only
with a relative argument, while `XMLHttpRequest`, `WebSocket` and `sendBeacon`
remain outright failures, because none of them has a legitimate use here.

*Reverses if:* never. The architecture requires it, and the reader-facing promise
is unchanged.

## 3F D-03 · Backfill depth is 19 monthly snapshots

Deep enough that Lens B has both a real six-month and a real thirteen-week
archived comparison from the first day, without waiting nineteen months to
accumulate them. Parameterised rather than hardcoded, so a deeper archive is a
flag and not a rewrite.

Backfilling costs nothing in fetch calls. The network is the expensive part of
this pipeline, and one bulk pull per instrument is sliced in memory at every
snapshot date.

*Reverses if:* enough of the coverage set accumulates history that a deeper
archive would actually be populated rather than mostly skipped.

## 3F D-04 · Snapshots store the raw semibeta and both quadrant moments

Every cell carries `raw_semibeta`, `quadrant_cov`, `quadrant_var_bench` and
`observation_count` alongside the 0–100 display `score`. The transform is
`clamp(floor(50 * raw_semibeta + 0.5), 0, 100)` — one-for-one with the benchmark
shows as 50, twice as much as 100 — and it is written into every file's
`methodology` block in both prose and formula.

This is the decision that makes the display transform cheap to get wrong. Because
the raw number is in the file, the transform can be changed and the entire
archive regenerated **with no network call at all**. `validate-snapshots.mjs`
rechecks every committed score against its own raw value, so the promise is
tested rather than asserted.

The floor-plus-half form is deliberate: Python's `round()` is banker's rounding
and would disagree with JavaScript's `Math.round` on exact halves, which would
make the validator fail on a handful of cells for no reason anybody could see.

*Reverses if:* a transform is chosen that needs a statistic not currently stored,
at which point store it — a field cannot be added retroactively to files already
committed.

## 3F D-05 · The notebook's source of truth is `.py`; the `.ipynb` is generated

A notebook diffs unreadably. Every execution rewrites counts and output blobs, so
a real change disappears into noise and a review becomes impossible.

`notebook/third_floor.py` is percent-cell format and is the file that gets
edited. `scripts/build-notebook.py` renders it to `third_floor.ipynb` with
outputs always stripped, and `--check` fails CI when the two drift — the same
generated-file pattern the family already uses for benchmark and mapping
modules.

The notebook itself is thin. Its first cell clones the repository and puts
`notebook/` on `sys.path`, so **the code that runs in Colab is the code the test
suite covers**, rather than a copy pasted into cells that drifts from it.

*Reverses if:* never.

## 3F D-06 · yfinance is the primary source; Stooq is the documented fallback

This inverts what the build spec says, on evidence gathered before writing any
of it.

Checked 2026-08-23: `https://stooq.com/q/d/l/?s=voo.us&i=d` returned an HTML
proof-of-work browser challenge rather than CSV — with and without a browser
User-Agent, with and without a date range. `pandas.read_csv()` against it yields
no usable data at all. On the same run, yfinance 1.2.0 returned full daily
history for **all 35 instruments** in the coverage set, and is the only source of
the three that hands back a dividend-adjusted close.

The spec's original reasoning against yfinance — that it scrapes an endpoint
needing a cookie handshake and breaks when Yahoo changes its site — is sound and
has not stopped being true. It is simply outweighed by the fact that the
preferred alternative does not currently work at all. Stooq stays first in the
ladder's *documentation* and second in its order, so if it drops the challenge
this self-heals with no code change.

What makes the inversion safe is the guard rather than the ordering. Every source
must clear it before its data is returned: not HTML, expected columns present, a
plausible row count, dates sorted and unique, every price positive and finite. A
challenge page, a rate-limit page and an error page all arrive as HTTP 200, and
any of them parsed loosely would look like a fund with very little history. The
guard raises and falls through instead — it never returns a short or empty
series, because a snapshot built from a challenge page would be committed to a
permanent archive.

*Reverses if:* Stooq drops the challenge, or yfinance's scraping breaks again as
it has historically. The ladder is built for both.

## 3F D-07 · A cell needs 20 observations before it is read without a marker

Below that, the cell still shows its number and carries a marker saying how few
days it rests on. The number is not withheld — a reader who can see the count can
judge it — but it is never presented as though it were as solid as the column to
its left.

When this was written the consequence was recorded as "nearly the whole 4wk
column carries the marker", and treated as acceptable disclosure. The first full
archive run showed that was too generous: **zero** of 2,672 4wk cells cleared the
bar, and 3F D-10 removed the column rather than the threshold.

Across the three columns that remain, the marker discriminates properly — about
a third of 12mo cells are thin, half of 13wk — which is what a flag is for.

*Reverses if:* evidence that a lower floor still reads honestly to a
non-specialist.

## 3F D-08 · Returns come from adjusted closes, and the archive is append-only

Two halves of one decision.

**Adjusted closes.** Several of these funds distribute. On an unadjusted series
every ex-distribution day is a sharp negative return for the fund and not for its
benchmark, which lands squarely in `fund_down_bench_up` and `fund_down_bench_down`
— and the first of those is the resilience quadrant this app most wants to read
correctly. Roughly four to twelve such days a year per fund, against about 250
observations at the twelve-month horizon, is enough to move a reading.

**Append-only.** The cost of adjusted closes is that adjustment factors move: a
month regenerated a year from now does not reproduce the month that was
published. So a committed snapshot is never rewritten from refetched prices. A
routine run adds new files and rewrites none, and
`scripts/ingest-snapshots.mjs` refuses to overwrite without `--force` — the rule
is mechanical, not a note somebody has to remember.

This does not constrain 3F D-04. Regenerating a `score` from a stored
`raw_semibeta` is exact, needs no network, and changes no measurement.

*Reverses if:* a total-return source appears whose factors are frozen per as-of
date, which would give both honesty and reproducibility at once.

## 3F D-09 · A snapshot is written when any horizon is computable

A fund is not required to have twelve months of history before it appears at all.
Where a window reaches back further than the fund's own prices go, that window is
blocked — with a sentence naming where the history begins and what to read
instead — and the windows that do fit are computed and published.

The window is never computed over a shortened period. A reading built from four
months of data and labelled *12 months* is a different statistic wearing the same
name, and every column of the table would then mean something different for a
young fund than for an old one.

A blocked horizon publishes no observation counts either: reporting the days that
happen to fall inside a window the app refused to compute over would put a number
on the page that nothing rests on.

**The consequence, which needed a new field.** Because a file can exist whose
twelve-month row is blocked, and the shift marker is defined as distance from
that row, the marker sometimes has no baseline to measure from. So the coverage
block carries `earliest_full_baseline_snapshot` — the oldest month whose 12mo
horizon is computable, or `null` where no snapshot for that fund has one. The
data layer cannot decide what the site does about that case, but it can hand the
site enough to detect it rather than rendering a marker measured from nothing.

*Reverses if:* the site finds a blocked baseline unrenderable in practice, at
which point the write rule tightens to require one.

## 3F D-10 · The 4wk horizon is removed; three columns ship

The report table was specified with four columns — 12 mo, 6 mo, 13 wk, 4 wk. The
first full archive run over all 31 tickers made the fourth indefensible.

A four-week window holds about twenty trading days. Split across four sign
quadrants that leaves a median of **four days per quadrant**, and the observation
floor is twenty (3F D-07). So across 2,672 cells in that column, the number that
cleared the bar was **zero** — 69% thin, 31% blocked outright. The threshold was
unreachable by construction: a 4wk cell could only have been marked reliable if
every single day in the window had landed in one quadrant.

Two fixes were considered and both rejected. Scaling the floor per horizon would
have made the marker discriminate within the column, but a semibeta from four
observations is not more trustworthy for being called acceptable — that is
relabelling the problem. Keeping the flat floor and moving the disclosure to the
column header would have been honest, but it amounts to printing a column and
telling the reader not to rely on any of it.

Removing it costs little and the remaining three still answer the question the
column set exists for: whether a fund's recent behaviour looks different from its
own longer-run behaviour. 12 mo, 6 mo and 13 wk span a year down to a quarter,
which is the range a buy-and-hold investor checking on a fund periodically can
actually act on.

**What it cost.** 22 of 545 snapshots lost their only computable horizon and were
removed, leaving 523. **LADM** (first traded 2026-06-26) lost every snapshot it
had and now carries none at all — it cannot reach even a thirteen-week window,
and the site's "too new for historical analysis" state is the correct thing to
show for it.

**How the archive was migrated.** In place, from files already on disk: the 4wk
entry dropped from each horizons array, snapshots left with nothing computable
removed, coverage blocks recomputed. Every surviving number is byte-identical to
what was measured. Nothing was refetched, so 3F D-08's append-only rule is
untouched — this was a schema change, not a re-measurement, and the distinction
is the whole reason 3F D-04 stores raw values.

*Reverses if:* the observation floor is lowered enough that a four-week window
can produce a cell somebody should act on — which, at four days per quadrant,
would mean lowering it past the point where the statistic means anything.

## 3F D-11 · A quadrant needs six days before it reports anything

The block threshold was `n < 2`, on the reasoning that two points are the
minimum for a covariance. Rendering the first archive showed that was not a
threshold at all.

52 cells carried readings between −56.65 and +33.57. Every one came from a
quadrant of five days or fewer where the benchmark's returns happened to be
nearly equal — variance as low as 2×10⁻¹¹ — so the ratio was a division by
almost nothing. The absolute variance floor of `1e-18` existed to catch exactly
this and was set orders of magnitude too low to do it.

The floor is now six observations, and it is a mathematical point rather than a
tuned constant: a covariance-to-variance ratio over two points is the slope of
the line through them and carries no information about whether the relationship
is real; over three to five it is barely more. Six catches all 52 blowups and
blocks 1,084 cells, 16.8% of those that previously carried a number. The
resulting range across the whole archive is −2.59 to 2.61, with nothing outside
it.

This is distinct from `min_observations_per_cell` (3F D-07), which is 20 and
*qualifies* a reading rather than withholding it. Two thresholds, two jobs:
below six there is no number, between six and twenty there is a number with a
marker saying how few days are behind it.

*Reverses if:* never below six. A ratio from fewer points is not a weak estimate,
it is not an estimate.

## 3F D-12 · The table shows the ratio itself, not the bounded score

3F D-04 set a 0–100 display score, `clamp(50 × ratio, 0, 100)`, chosen before
there was any data to check it against. The first rendered table showed what it
does to real readings: **every negative clamps to 0**, and negatives are not rare
where it matters most — 32.7% of *fund up, market down* and 40.5% of *fund down,
market up*. A ratio of −0.82 and a ratio of 0.001 printed as the same `0`.

That is the failure INV-2 exists to prevent, wearing a different costume. A zero
and an unknown are opposite claims; so are "the fund barely moved" and "the fund
moved substantially the other way", and the scale collapsed them. It landed
almost entirely in the two rows an app about downside behaviour most needs to
read honestly.

The rows were checked before being changed rather than assumed broken. Across
overlapping 12-month and 6-month windows, once 3F D-11's blowups are removed, the
opposite-direction rows track about as well as the same-direction ones —
correlations of 0.51 and 0.78 against 0.69 and 0.74. There is real signal there,
and the scale was flattening it.

So the table prints `raw_semibeta` to two decimals with an explicit sign, and it
has a reading that needs no scale at all: **for every 1% the market moved on days
of this kind, the fund moved this much.** A negative reads as "the fund's move ran
the other way".

`score` stays in the document. It is not removed, because a field cannot be added
back to files already committed and something may yet want a bounded rendering —
but `methodology.score_normalization` now states plainly that it cannot represent
a negative reading and is not what the report shows, and a new
`methodology.reported_value` says what is.

The shift threshold moved with it, and is the same rule rather than a new one:
15 points on a scale of 50 × ratio is 0.30 in ratio units. It now marks 8.2% of
comparable cells, against the 9.8% the points version marked.

*Reverses if:* a bounded scale is found that represents the negative range
honestly and reads more easily to a non-specialist than a two-decimal ratio.

## 3F D-13 · Lens B matches its column to its lookback

`AGENTS.md` guessed that Lens B would compare the 12-month column of each
archived report, as the most statistically robust one. Measured against the
archive, that guess was wrong in a way that mattered.

Fixing the column at `12mo` compares windows that overlap: by half at a
six-month lookback, by three quarters at thirteen weeks. Most of the resulting
"change" would be the same days measured twice, and the thirteen-week version
barely moved at all — a median change of 0.045, against 0.117 for the matched
column. A comparison whose answer is mostly determined by the days both sides
share is not a comparison of two periods.

So the six-month lookback reads `6mo` on both sides and the thirteen-week
lookback reads `13wk`. The two windows are then exactly adjacent and share no
days: the six months to July against the six months before those. That is a
sentence a reader can picture, and it is true.

The cost is accepted rather than hidden. Matched columns block more often, so
33% of the six-month comparison's cells and 43% of the thirteen-week one's are
not comparable, against roughly 10% had the baseline been used. A cell that
cannot be compared shows a dash and the legend says a dash is not a reading of
nought.

Three further rules, each of which refuses rather than approximating:

- **Schema versions must match on MAJOR.** Two reports worked out differently
  would compare two methods while claiming to compare two periods.
- **The benchmark must be present in both reports**, or the two sides answer
  different questions.
- **A column blocked on either side takes the whole comparison with it.** Four
  dashes in a row explain nothing; one sentence does.

The threshold is the same 0.30 used everywhere else, deliberately — one number
for the reader to learn. It marks more often here (16.7% and 14.0%, against 8.2%
in Lens A), and that is the honest result rather than a miscalibration: disjoint
periods genuinely differ more than overlapping windows within one report.

*Reverses if:* the shorter columns are found to block so often that the
comparison is unavailable more than it is available. At a third and a
two-fifths, it is not there yet.

## 3F D-14 · Lens C shows both readings, not only the gap between them

`AGENTS.md` describes Lens C as "per state per horizon, the delta between their
scores" — four rows by three columns of differences. Measured against the
archive, a difference on its own does not say what was found.

Taking every pair of tracked funds at their most recent shared month, on the
twelve-month window against the universal anchor: a difference of +0.30 turns up
with the higher fund sitting anywhere from +0.04 to +0.71, a spread of 0.67. The
same gap is one fund moving nearly as far as the market and the other moving a
little less, or one moving a little and the other not at all. Those are different
findings and the delta cannot tell them apart.

So the table is three columns — the first fund, the second fund, the difference —
over one window length at a time, with a chooser for the other two. That is the
shape Lens B already taught this reader, and it keeps INV-1: no figure without
what it was worked out from.

The cost is that all three windows are no longer on screen at once. It is small:
every one of the 435 possible pairs can answer all three windows at their latest
shared month, so the chooser never leads anywhere empty. Availability overall is
better than either other lens — 3.3% of cells are not comparable, against Lens
B's 33% and 43% — because both sides are read at the same date over the same
window, and only a genuinely empty quadrant blocks a cell. 26.1% of cells clear
the 0.30 threshold, so the marker is doing work without covering the table.

Four things are refused rather than approximated, the first two being the
constraints `AGENTS.md` asks this lens to enforce rather than support:

- **The same month on both sides.** Otherwise the gap is partly the two funds
  and partly two stretches of market, with nothing on the page separating them.
- **The same benchmark on both sides**, defaulting to the universal anchor,
  which is the only one every fund here carries and so the only one that makes
  an arbitrary pair comparable at all.
- **The same schema MAJOR**, as in Lens B and for the same reason.
- **A fund set beside itself**, which can only ever show that a fund behaves
  exactly like itself.

A fifth: where the two documents disagree about the shift threshold, nothing is
marked. One number for the reader to learn means it has to be the same number on
both sides, and an unmarked table is honest where a mismarked one is not.

*Reverses if:* readers are found to want all three windows at once more than
they want the levels — at which point the difference-only grid is a second view,
not a replacement for this one.

## 3F D-15 · The registry's provenance notes are not reader copy

`tickers.json` carries a `benchmark_note` for twelve funds, explaining why each
one's anchor is what it is. Those notes were being rendered verbatim on the
fund's report.

They were written for whoever maintains the file, and they read like it. FGSI's
ended "a separate income-overlay caveat may be worth adding" — an open question
addressed to the builder, shown to a reader as though it were a caveat. It also
printed the field name `defined_outcome_caveat`, and the phrase
"path-dependent/capped". HOLA's, BUFY's and BUFI's cited `3F D-01`, an address in
a file the reader has never seen. DBMF's said the comparison "shows
diversification benefit vs. equities" — a verdict, which is the one thing the
copy rules exist to keep off this page. Several carried straight apostrophes the
deck's own typography lint would have caught.

None of it was caught because the lint walks `packages/copy`, and this prose
lives in a data file.

So: `benchmark_note` stays exactly as it is and stops reaching the page. It
names prospectus and marketing sources and does not simplify them, which is what
makes it worth keeping in a registry and in an append-only archive. A second
field, `benchmark_note_plain`, says the same thing in the reader's voice, and is
the only one the site renders. The registry schema requires the second wherever
the first is present, `registry.py` refuses to load a file that breaks that, and
`scripts/lint-registry.mjs` runs the deck's own banned-word and typography lists
over the plain notes in CI, plus checks for the four faults above. Run against
the prose that was actually shipping, it produces six findings.

No snapshot was rewritten. The archive keeps the provenance note it was
published with, which is the right record for an audit trail; the page reads the
reader-facing note from `data/index.json`, which is regenerated from the
registry.

*Reverses if:* a way is found to write one note that serves both purposes
without losing the source names. Two readerships, two registers, is the honest
reading of why the first attempt failed.


## 3F D-16 · A missed month is added late, and adds to the archive only

The run went unexecuted after August 2026, so three months had no report. A run
could only ever produce the single most recent month, which would have left a
permanent gap at 2026-08 and 2026-09, and `--backfill` overlaps months already
published.

`--months N` produces the last N completed months and nothing else. The missed
reports were computed on 2026-11-06 at their own month-end dates, from a single
pull made that day. So they differ from what a run on time would have published
by whatever adjustment factors moved in between — the same drift 3F D-08
accepts, and small: about 1e-6 between the two runs of 2026-07. Each file's
`generated_at` shows it was produced late.

The same pass corrected two faults in the path itself. The notebook cloned a
repository URL that does not resolve, so its first cell failed. And the
command-line run never passed the published archive, repeating the coverage
fault 3d6a53f fixed only in the notebook. It now does, and refuses to start
without an archive unless this is a backfill: an absent archive reads as empty,
which would quietly report the fetch boundary as each fund's inception.

*Reverses if:* never for the rule that a late report is dated by its own
month-end. If adjusted-close drift is ever found to matter at this scale, the
disclosure belongs on the page rather than in `generated_at`.

## 3F D-17 · The report leads with the money, then exposure and fit

The table printed `raw_semibeta` and called it "for every 1% the market moved,
this fund moved this much" (3F D-12). A survey on 2026-11-06 tested that, and it
isn't what the number is. `raw_semibeta` is a slope about a quadrant's own means.
On the same-direction rows it lands near the real size ratio (median gap 0.07 to
0.09). On the opposite-direction rows the median gap is 0.36 to 0.43.

The owner's aim for capture was to show what happened to the money invested. So
the page now answers that first, then explains it:

- **What $100 became**, fund and market, with distributions reinvested, and the
  deepest fall from a high inside the window, which a good end result can hide.
- **An average day, per $100**, fund and market, across market-up and market-down
  days.
- **The per-1% sentence**, now true: net capture, the fund's summed daily return
  over the market's, across every day the market moved that way.
- **Fit**: the share of daily movement lining up with the benchmark, plus how
  often the fund went the other way.
- **Same-direction semibeta**, in a closed detail section, as a second way of
  measuring those days. The owner kept it because it firms up the capture values.
  The page does not claim it confirms them.

**Net capture, not quadrant capture.** The quadrant version in
`analysis/capture_quadrants.py` drops the days a fund went against the market, so
it is a volatility ratio: rank correlation 0.996 to 0.998 with fund volatility
over benchmark volatility. DBMF showed 0.93 and 0.86 against a net 0.18 and 0.05.

**Summed, not compounded.** Compounding a year of up days takes the market to
about +130% and its down days to about -51%, and that curvature falls on the
market far more than on a fund carrying a fraction of it. A fund holding exactly
40% of every move would read about 0.30 up and 0.42 down, an asymmetry that does
not exist. The sum is also exactly the ratio of the two average days, so the
sentence and the dollars are one fact. For the same reason the $100 is not split
into up-day and down-day totals: "the market made 130% on its up days" is true
and misleading.

**Growth earns its own row.** BUFZ's capture of 0.40 and 0.34 does not imply its
result. Exposure does not give the money.

**Fit gates the sentence.** Below an R² of 0.25 the per-1% sentence is replaced by
one saying the benchmark explains too little to describe the fund. The money rows
stay. The rule sits in the gap the set has: DBMF reads 0.00 to 0.05 on its own
anchor and the next lowest fund 0.37. BUFY against VOO at 13wk also trips it,
once, which is the rule working: VOO isn't that fund's benchmark.

**Retired from the page.** The opposite-direction rows (reliability 0.37 and
0.00, disjoint-window persistence 0.43 and −0.10), any up-minus-down figure
(reliability 0.00 to 0.06), and the green and red row tint, which marked what a
row was built to do and has no meaning on these rows. Computation is unchanged,
so all of it stays in the snapshots.

**Dots, measured against shuffled days.** Lens A on same-direction rows stays
(7.5% real, 1.7% shuffled). Lens A on opposite-direction rows goes with the rows
(10.1% and 15.2%). Lens B goes entirely: at six months a dot fired as often on
shuffled days (3.3% and 3.5%). Lens C stays, on the two per-1% rows only: on the
real report files, all 309 gaps of 0.30 or more across 435 pairs were beyond two
standard errors.

Measured on the committed report files: capture reliability 0.969 both ways,
disjoint six-month persistence 0.91 up and 0.95 down, 0.82 and 0.89 at thirteen
weeks. Days against the market are weaker: 0.61 at six months and 0.28 at
thirteen weeks, so read that row at the longer windows.

*Reverses if:* a measure is found that says more about the money than these do,
or the fund-level asymmetry this report does not show turns out to be separable
with more history. Neither the capture figures nor the dots are permanent: rerun
the shuffle test as the archive grows.

## 3F D-18 · The report's figures live in a second archive

Net capture, growth and fit need full-window returns, and a snapshot stores only
quadrant moments. 3F D-04's closing line said this would come: a field cannot be
added retroactively to files already committed.

Rewriting 615 snapshots would have reversed 3F D-08, even though the semibeta
cells reproduced from a fresh pull to within 0.00014. Adding the fields to new
months only would have left the page with nothing to show until December, and the
six-month history empty for half a year after.

So `data/_reports/<TICKER>/<YYYY-MM>.json` sits beside the snapshot archive. The
snapshots stay byte-identical and go on being written, and every run writes one
report per snapshot month, which keeps the month sets equal by construction.
Reports have their own schema version, `schemas/report.schema.json`.
`scripts/validate-reports.mjs` checks both archives agree on month, date and
benchmarks. Reports are append-only, by the same mechanism as snapshots.

The 615 historical reports came from one pull on 2026-11-06 and 07, so their
`generated_at` is later than the months they describe, as in 3F D-16. Adjusted
closes drift the same small amount that decision accepts, and the fund page reads
the report and its snapshot together, so a gap that size cannot be seen.

The one-off backfill surfaced a fault in the path: `ingest-snapshots.mjs` wrote
each run's manifest to `data/_runs/<date>.json`, so a second run on one day would
have replaced the first run's record. It now takes the next free name.

*Reverses if:* the two archives are ever merged at a schema break, at which point
3F D-08 has to be argued again on its own terms.

## 3F D-19 · Two earlier readings, corrected

Appended rather than edited, as this file requires.

**3F D-12** read `raw_semibeta` as how far the fund moved, which 3F D-17 corrects.
It also said the opposite-direction rows "track about as well" as the
same-direction ones, on correlations of 0.51 and 0.78. Those came from 12-month
and 6-month windows that overlap by half, so much of the agreement was the same
days counted twice. On disjoint six-month windows the two rows persist at 0.43
and −0.10.

**3F-O-05** closed on FGSI's up-participation sitting +0.05 and +0.06 above its
down-participation. Differences that size can't be told from nothing: at the
latest twelve months the same difference is −0.04 with a standard error of 0.12.
The decision not to add an income caveat still stands, because it needed only the
absence of evidence for the caveat's claim. The stated reason was stronger than
the data.

*Reverses if:* never. These are corrections of fact.

## 3F D-20 · Capture over time reports each side, not the gap between them

The owner asked for month-over-month capture: the latest month's percentage
change, and whether the spread between up and down capture had widened or
narrowed over three and six months, to see how these funds are responding to the
current market against earlier ones.

**Each side, no spread.** Measured in `analysis/capture_trend.py` over 4,797
comparisons on the archive's own windows, reproducing it to within 0.000007. A
change in up or down capture beat the same days shuffled by the week 18% to 40%
of the time, against 5% by chance, with week-split reliability of 0.40 to 0.78. A
change in up-minus-down beat them 4.7% to 9.3% of the time, with reliability of
−0.07 to +0.08. The two sides move together (rank correlation 0.63 to 0.92), so
what shifts is how much of the market a fund carries, not the gap between its two
sides. This extends what 3F D-17 found of the level to its change. The page says
whether each side is higher or lower, and the gap stays off it.

**Why weeks, not days.** A fund's residual against its benchmark bounces from one
close to the next, with a median lag-1 autocorrelation of −0.20. Summing alternate
days cancels part of it, so a single-day shuffle runs too wide and an odd/even
split comes out negatively correlated by construction. The first pass read −0.30
to −0.67 and that was the bounce, not the funds.

**No new archive.** Reports have no one-month window, and a one-month capture
would rest on 9 to 11 days a side, all below the floor of 3F D-07, with the weakest
reliability of anything tested (0.28 to 0.36). The section reads the 13wk, 6mo and
12mo columns already published, opening on thirteen weeks as the closest to the
current market. Nothing in the notebook, the schemas or the archives changes. The
price is overlap: a thirteen-week reading a month apart shares about two thirds of
its days, and the page says so for the window chosen.

**The percentage has a guard.** It is taken over the earlier reading's size, so
that a negative reading falling shows as a fall. It is withheld below an earlier
reading of 0.10 and across a change of sign, where the plain difference shows
instead: 0.1% to 3.2% and 0% to 0.2% of comparisons.

**Direction has a band.** Inside it the page says "about the same": 0.13 and 0.14
at thirteen weeks, 0.08 and 0.11 at six months, 0.04 and 0.06 at twelve, for three
and six months back. Each is the median across fund-months of the 95th percentile
of the shuffled change, rounded up. Reports store sums and not squares, so a
fund's own noise cannot be worked out on the page, and the band is flat. That
leaves it imperfect: at these lookbacks 27% to 41% of real changes clear it, and
5% to 18% of shuffled ones do. The legend says some of what clears it is chance.
63% to 70% of readings land on "about the same", which is the honest answer for
those funds. Still no dot (3F D-17).

**No colour.** Lens B's green and red would read as good and bad, and a rise in down
capture means the fund took more of the market's falls. The sign and the word
carry it, in neutral type.

**Nothing says why.** The market's own result travels with every row, and the copy
never attributes a change to the fund's instruments or its outcome period, which
3F-O-07 leaves untested. No list across funds: per-fund only, under the scope
boundary.

*Reverses if:* the spread's change clears shuffled weeks as the archive grows, so
rerun the script. Storing squared returns in a future report version would allow
a band per fund.

## 3F D-21 · The analysis is published as an OBSERVER Folder, and it ranks

The owner wants the analysis readable by agents in the repository and downloadable
from the site, to add to a conversation with any AI system. `OBSERVER/` does that,
in OBSERVER Format 0.1. It is additive: no report page changes.

**It ranks, and this is a decision rather than an oversight.** The format's top
layer is ordered, which runs against "does not rank funds" and against 3F D-20's
"no list across funds". The owner authorized it: reporting metrics in order with
the numbers and their derivation shown is a different act from assigning grades to
funds or writing sentences about predicted performance. The utility outweighs the
old statement, so the claim leaves the site footer and the README. This narrows
3F D-20 to the site's pages, which still read one fund at a time. Grades, verdicts
and predictions stay forbidden, and generated prose passes the copy lint.

**Top five and bottom five on eight measures.** Up and down net capture and up and
down same-direction semibeta over twelve months, and up and down capture change at
both lookbacks. "Bidirectional semibeta" means those two rows: the opposite-direction
ones stay out (3F D-17), as does up-minus-down (3F D-20). 80 objects, against the
4 a stricter rule would have elevated, so the tables at the head of the file are
the readable layer.

**Against VOO, so the funds can be read together.** The same reasoning as Lens C.
This has a cost the folder states: a fund whose own benchmark is not VOO ranks
partly on that mismatch, and its changes are noisier. Clearing both lookbacks in
one direction happened on 12% to 17% of shuffled weeks against VOO for those funds,
and 2% to 3% on a fund's own benchmark. Own-benchmark readings are in perception,
unranked.

**Evolution uses matched windows (3F D-13).** Thirteen weeks at three months back,
six months at six. Each change carries its 3F D-20 band, and `within_band: true`
marks one that could not be told from shuffled days. These are listed rather than
removed: the ranking orders numbers, and the flag says what a number can bear.

**The raw layer is report sums, not prices.** Everything recomputes from the sums
and quadrant moments already published. How days became sums cannot be checked from
the folder, which says so. Daily prices stay out for three reasons: republishing a
vendor's series in a bulk download needs a terms check first, it would need a
notebook change, and adjusted closes drift (3F D-08), so older months would only
reproduce approximately. `raw_semibeta` recomputes from its stored moments exactly.

**Its formulas are what runs.** Values come from executing the published strings.
The build refuses to write if one disagrees with a stored figure or with
`captureTrend.ts` anywhere in the archive, and the bands are read from the core so
there is one copy. `generated.at` is the real build time, as the format now
requires, and `--check` ignores it. The `OB_SKILL.md` first supplied predates this.

**A correction, appended as this file requires.** 3F D-13 and 3F D-20 say adjacent
windows share no days. They share one: the boundary day, which is the last day of
the earlier window and also falls in the later one. The Observer says so. The site
copy still says none, and one day in 63 or 126 does not change any figure's reading.

*Reverses if:* the rankings are read as grades in practice, in which case the top
layer moves to the stricter rule, or a terms check clears the prices for inclusion,
which would let a reader rebuild the sums.

## 3F D-22 · A fund's costs are disclosed, never deducted, and kept in their own archive

The owner wants returns after fees, an adviser's fee and inflation. The first of
those is already done. A fund's costs come out of its net assets every day, so its
price, and every return worked out from adjusted closes, is already after them. That
includes the costs of the funds it holds. Taking the expense ratio off the archive's
returns would charge the reader twice. So the page states the costs as an amount
already inside its figures, and nothing subtracts them.

**Source: the fund's own prospectus, as filed.** Every open-end fund's fee table is
filed with the SEC in XBRL (`oef:` taxonomy), per share class: management fee,
12b-1, other expenses, acquired-fund fees, gross, waiver, net. That is the fund's
regulatory statement of its costs, free and machine-readable, with no issuer pages
to scrape. All 31 funds and all four anchors were found on 2026-11-08. Each fund
and anchor now carries `sec_series_id` and `sec_class_id` in the registry. Seven
classes (SFLR, RFLR, BALT, BUFF, IVVM, IVVB, CPSL) are on EDGAR with no ticker
attached, and only their identifier finds them.

**For a fund of funds, the management fee is the small part.** BUFR, BUFQ, BUFZ,
BUFX, BUFD, BUFY, BUFF, CPSL, PSFF and LADM charge 0.10% themselves and 0.49% to
0.90% through the funds they hold. The page names both.

**`data/_fees/<TICKER>/<YYYY-MM>.json`, one per report month, append-only.** It
records the fee in force at that month's as-of date: the latest fee-tagged filing
dated on or before it. Fees do change. BUFR's December 2024 table was a 0.20% fee
with 0.10% waived, and its December 2025 table is 0.10% with nothing waived, with
the same net either way. A file per month keeps that history without rewriting
anything. The anchors get files too, under their own tickers.

**Filing date stands in for effective date.** A 485BPOS can take effect on filing or
on a later stated date, and the tagged facts do not say which. Every file says so.

**QQQ is recorded by hand before 22 December 2025.** Until then it was a unit
investment trust, whose prospectus states 0.20% in prose and files no tagged fee
table. The registry carries that period with its source. Tagged tables start with
the open-end fund's filing of 19 December 2025, at 0.18%.

*Reverses if:* the archive's returns stop coming from prices net of costs, for
instance from an index rather than a fund. Then the costs would have to be taken
off, and this decision argued again.

## 3F D-23 · After an adviser's fee and inflation, worked out on the page

**What it shows.** For each window: $100 in the fund, in the market and in
three-month Treasury bills, in money of the window's last month, plus how much
prices rose. An adviser's fee of 1% a year can be switched on or off. It starts
on, because the owner expects most readers to hold these funds through an
adviser. It is charged to the fund, the market and the bills alike, since an
adviser charges on whatever they hold for you.

**Worked out when the page is drawn, not archived.** Consumer prices for the newest
month are not out on the monthly run date, and the owner chose to show the latest
published month as a marked stand-in rather than withhold the figure. A stand-in has
to give way by itself when the real figure arrives, and an append-only file cannot
do that. Every input is already committed (the report's growth and window dates,
the fee file, and the two series), so `realReading` in `packages/core` computes the
figures from them when the page loads. The same is done for Lens C (3F D-14).

**Consumer prices: CPIAUCNS**, all urban consumers, not seasonally adjusted. The
adjusted series is revised every year, which would move figures already shown, and
over a whole window the season washes out of a ratio of two levels anyway. A window
is deflated by the ratio of its end month's level to its start month's.

**October 2025 was never collected** (the federal shutdown), and FRED lists it as
missing. A window that starts or ends there uses the geometric midpoint of
September and November and says so in the cell's tooltip. The committed series
keeps the gap as published.

**Bills: DGS3MO**, the three-month constant-maturity yield. It is a bond-equivalent
rate, so it compounds directly, unlike the discount-basis auction rate. Each daily
reading holds until the next one.

**Rate series are whole files, merged.** `data/_rates/CPIAUCNS.json` and
`DGS3MO.json` gain observations each run. The ingest refuses one already published
that comes back different. Neither series is revised, so such a change means
something upstream is wrong.

**The FRED key is never in the repository.** In Colab it is read from secrets,
locally from `FRED_API_KEY`, or from a local file that is now gitignored. When no
key is present, the run uses FRED's public CSV instead.

**Taxes are not included yet.** Short- and long-term rates depend on the reader, on
the account type and on how the fund's distributions are characterised. That
calls for its own decision.

*Reverses if:* the stand-in for the newest month proves misleading in practice, in
which case it is withheld until published, or readers turn out mostly to hold these
funds themselves, in which case the adviser's fee starts off.

## 3F D-24 · 620 Check Street: the numbers lead, and downside capture is a loss buffer

The owner asked for the presentation to put human reading first, and authorized
every departure from the house design rules below.

**Name and look.** The site is titled 620 CHECK STREET, white lettering on
street-sign green. That sign is the only green on the page. The page is white with
black ink. Arsenal sets the title and every heading, Newsreader stays for body
text, and JetBrains Mono sets the figures. Arvo is gone. All four faces are
embedded as before (SF-18). Accents are bright blue, orange, violet, sky and gold:
each table group and section has one, and none is green or red, so a colour says
which section a figure is in and never whether it is good.

**Colour now marks direction of change.** It did not before (3F D-20 said "no
colour"). Blue is up, orange is down, and grey is about the same. The sign and
the word still travel with every change, and a change that rounds to nothing gets
no colour.

**The loss buffer.** Downside capture is shown as one minus itself: 0.76 carried
reads as a loss buffer of 0.24. Above 1, the fund rose overall while the market
fell. Below 0, it fell further than the market. Each case has its own sentence.
The change is in `readMeasure` (`loss_buffer` replaces `capture_down`), so the
report, Lens B and Lens C read the same figure. The capture-over-time engine reads
capture by default and the page asks for the buffer: the OBSERVER Folder and its
replication check keep downside capture unchanged. The trend's bands are sizes, so
they apply as they were. Its percentage changes and the below-0.10 withholding rule
now act on the buffer, because that is the figure on the page. Funds that track
the market closely have buffers near 0, so they will show "a plain difference"
more often than they did.

**"Upside capture" is allowed on the page.** "capture" was on the jargon list. It is
the term fund factsheets use, and it is the natural partner of the loss buffer.
The render test exempts that one phrase.

**The numbers lead.** Each report opens with five cards for the longest window
that computed: what $100 became, the same in today's money, upside capture, loss buffer
and fit. Then come the tables, each under a coloured heading with one line of
context. Every longer explanation (mechanisms, legends, limits, the outcome-period
caveat, and the Lens B and Lens C prose) is in a closed "How to read this". The
caveat's title stays visible near the top, so it is still prominent. "Prices rose
by" is now "Inflation". The fund list leads the front page.

*Reverses if:* readers misread the loss buffer as a promise about future falls. In
that case the per-1% sentence, which always states what was carried, moves above
the cards.

## 3F D-25 · Selected reports: dated studies that set funds side by side

The owner asked for the Gain Exposure study (YTD 2026, with 4 and 5 November) to
live on the site as a selected report rather than only as a private draft, and
authorized each departure below on 2026-11-09.

**Dated and frozen.** A selected report is computed once in `analysis/<study>/`
and committed to `data/_studies/<id>.json`. It is not rebuilt by the monthly run
and says on its face that its figures are fixed as of its publication date. Its
price cache is not committed, as with `analysis/capture_trend.py`. What is
committed is the analysis, its tests, its `results.json`, and the document the
page reads, which `export.py --check` proves is what those results produce.

**Funds side by side, on this page only.** The report sets every fund in a table
and a chart, against 3F D-20's "no list across funds", which 3F D-21 had already
narrowed to the site's pages. This narrows it once more, to selected reports:
fund pages still read one fund at a time. Rows run by group, then sub-group, then
by E, with every figure and its range shown and a Limits line saying the order is
not a ranking. No grades, verdicts or predictions, as everywhere else.

**Holdings set the groups.** Each fund's latest public NPORT-P at the SEC is
summed by kind of holding, and the largest kind sets the group: equity sleeve with
a hedge, or synthetic long, each with two sub-groups. A held fund is looked through
one level. The owner approved every grouping by hand, and each filing's address is
in the document. Holdings are read for nothing else. The sub-group whose stocks
come through IVV is named "Stocks held through an index ETF", and the page states
how far its funds' upside capture runs, from quarterly ladders near 0.58 to Max
Buffer funds near 0.11, rather than splitting it.

**Gain Exposure.** E = (1 − B) ÷ U, down capture over upside capture on the
site's net capture (3F D-17), summed and never compounded. The market reads 1, and
E is above 1 exactly when U + B is below 1. Each fund's E carries a 95% range from
a week-block bootstrap, 4,000 draws (3F D-20: daily residuals reverse the next
day), and is called above or below 1 only where the whole range is.

**What the rolling study found is a caveat, not a section.** Read monthly over the
archive's thirteen-week windows, a fund's E changes from quarter to quarter by
about as much as shuffled weeks would give (4% to 7% of changes beat them, against
5% by chance), while U and down capture are steady facts about a fund. The page
says, in Limits, that each fund's E is this year's reading and not a fixed trait.
The rolling study itself stays unpublished while two more of its dynamics are
examined.

**The first charts on the site.** Inline SVG, drawn from the document by the view,
with text through `textContent` only. Colour marks a section or which way the
market moved. Whether a fund's E sits above or below 1 is said in words, in plain
ink: blue for one and orange for the other would read as a verdict.
The SVG namespace, `http://www.w3.org/2000/svg`, now sits in the bundle as a
name passed to `createElementNS`. It is never fetched, and the Pages workflow's
external-origin check allows that one exact string and nothing else.

*Reverses if:* readers take the side-by-side tables as a ranking. In that case the
tables move behind the fund chooser and only the group figures stay in the open.

---

## 3F D-26 · Gain Exposure replaced: 4 to 23 November in place of 4 and 5

The owner asked on 2026-11-24 for the Gain Exposure report to be replaced on the
site by one whose special period runs from 4 to 23 November. The market behind the
first edition did not stop on 5 November: VOO fell further on 20 November, and rose
further on 23 November, than on any day of the year before 4 November.

**A published report can be replaced, never edited.** 3F D-25 said a new report is
a new id and never an edit of a published one. That holds. The replacement is
`gain-exposure-2026-11-23`, computed in `analysis/gain_exposure_2026-11-23/`. The
first edition's document leaves `data/_studies/` (git keeps it), its analysis stays
committed as the record, and `#/selected/gain-exposure-2026-11` forwards to the
replacement. Replacement takes the owner's word, as this one did.

**The year is unchanged.** 2 January to 3 November, the same grouping (approved
2026-11-09) and the same bootstrap seed. On a fresh pull every fund's year-to-date
U, B and E reproduced the first edition within 1.4e-6, and no settled label moved.

**The window is pooled and also shown day by day.** Its own U, B and E come from
its rising and falling days through `market_side`, so a side with fewer than six
days gives no figure (3F D-11). VOO rose on only five of the fourteen days, so
against VOO and EFA the window has no U and no E of its own. A group median of
those is shown only where every member has one: a median of the funds that happen
to have a figure would describe a selection. The figure every fund has is the
window's Gain Exposure on the year, the window's down capture over the year's U.
It is the same number as the give-back, the window's falls over the year's summed
rises, fund over market, and it generalizes the first edition's "5 November's E"
exactly. No range: three weeks are too few week blocks to resample.

**Day by day against VOO for the groups.** On their own benchmarks the funds' days
need not point the same way (a QQQ day can rise while VOO falls), so the group
medians in the daily table are always against VOO, as the group panels already were.

Schema 2.0 replaces `special_days` and the `nov4`/`nov5` readings with
`special_window`, `window`, `days_in_window` and `giveback`. The validator proves
the window's identities as it does the year's.

*Reverses if:* the owner wants the first edition back beside this one. In that case
its document returns under its own id and the forward is removed.

---

## 3F D-27 · The site becomes a research paper on holding to term

**Decided:** the front of the site is a research paper that treats each buffer as
insurance with a start date, an end date and a claim. It estimates how often the
cover has paid, prices it, and compares the two. The monthly reports, the archives
and the selected reports are kept whole and move under a Fund reports tab.

**Why.** The owner relayed a registered investment adviser's point: these funds are
built to be held until their duration, as a bond is. The monthly reports measure
daily movement, and the contract makes no promise about daily movement.

**What this amends.** The scope boundary said the site is not a research instrument
and carries no measure of uncertainty beyond the thin-data flag. For the paper only,
both are lifted: it gives 90% ranges and historical frequencies. It still gives no
advice, grade or forecast, and fund pages keep the old boundary. The paper's text is
outside the banned-word lint, because "insurance" and "protection" are its subject.

**How prices are made.** A Black-Scholes-Merton put spread, with volatility from the
VIX family and two settings, a level ratio and a slope across strikes. The settings
are fitted to 37 caps the funds filed with the SEC. Fitted to the 21 contracts that
began before 2026, they predict the 16 that began in 2026 with an average miss of
0.32 points. The weak spot is applying them back to 1990, and the paper says so.

**What it found that cuts against the premise.** Fifteen of the 31 funds are ladders,
with no day on which the stated terms cover the whole fund. A plain mix of stocks and
bills beat the first-10% buffer after fees. Both are in the main findings.

**Numbers are never typed.** `study.py` writes `results.json`; `build_paper.py` fills
the templates from it; `--check` runs in CI. Prices are fetched to an uncommitted
cache, because republishing them is not ours to do. The checks run without it.

**The page looks like a repository.** Files, a README, source view, open questions and
revisions, with documents in place of code. It reads `paper/index.json` and the files
that lists, same-origin, so 3F D-02 holds. Links out of the paper are ordinary links
that the reader chooses to follow.

*Reverses if:* a licensed set of option quotes shows the fitted settings are wrong for
earlier decades, in which case sections 3 and 5 are redone and the revision list says so.

---

## Open

| # | Question | Blocking |
|---|---|---|
| ~~3F-O-01~~ | ~~Shift threshold.~~ **Closed:** a flat 0.30 in ratio units, chosen from the archive's own distribution. See 3F D-12. | — |
| ~~3F-O-02~~ | ~~What the shift marker does with no 12-month baseline.~~ **Closed:** nothing is marked, and the report says why once above the table. About a fifth of the archive is in this state. | — |
| ~~3F-O-03~~ | ~~Which archived column Lens B compares against.~~ **Closed:** matched to the lookback, so the two windows are disjoint. See 3F D-13. | — |
| ~~3F-O-04~~ | ~~The wording shown for a ticker outside the tracked set.~~ **Closed:** a distinct view from the too-new one, because they are different facts. | — |
| ~~3F-O-05~~ | ~~Whether FGSI wants its own income-overlay caveat.~~ **Closed: no.** The caveat's premise is that writing calls for income compresses upside participation. FGSI's readings say the opposite — its up-participation runs *above* its down-participation in both months it has (+0.05 and +0.06), putting it on the un-compressed side of a set whose most compressed member sits at −0.13. A caveat asserting something the archive does not show is the failure mode this app exists to check for. What FGSI actually needed was the thing every fund with an inexact anchor needs, and that is 3F D-15. | — |
| 3F-O-07 | Whether the outcome-period caveat is true of these funds. It says a reading reflects where a fund sits in its current stretch as much as how it behaves in general. That premise has never been tested, and most of this set is laddered, which would dilute it. Testable on the dated rungs (MAXJ, SMAX, DMAX, MMAX) against their reset months. 3F D-27 bears on it without closing it: in simulation a ladder's results stay close to one contract's on average and differ by a couple of points in single years. | No |
| ~~3F-O-06~~ | ~~Whether LADM stays in the registry with no snapshots.~~ **Closed: it stays.** Dropping it would make the site answer "LADM is not one of the funds followed here", which is false — it is followed, and it is too new. Those are different facts and the site already has separate views for them. Inception 2026-06-26 gives it a thirteen-week window around late September 2026, at which point it starts producing files on its own. | — |

Those six are closed. Every one was render-time or cosmetic, and every
snapshot already carried the raw numbers the answers needed — no question in
that group ever cost a refetch. 3F-O-07 is open.

3F-O-05 is worth reading twice, because it closed the other way from the way it
was posed. The question assumed a caveat was missing; the archive said the
caveat would have been a claim. What was actually wrong was a note nobody had
thought of as prose at all (3F D-15).
