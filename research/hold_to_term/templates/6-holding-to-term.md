# 6. Holding to term

## The promise was kept

{{int scorecard/with_price}} matured contracts belong to funds that were trading before the period began, so we can compare the fund's actual return with the outcome it stated. The largest gap was {{pts scorecard/gap_worst@2}}. The average gap comes to {{pts scorecard/gap_per_year_abs@2}} a year, in line with fees of 0.50% to 0.85%.

One of them shows the point plainly.

![SPY and FHDG from February to May 2025. SPY falls 17.2% and FHDG 12.8% by 8 April; at term SPY is down 1.0% and FHDG 0.2%.](figures/4-one-term.svg)

FHDG began a term in February 2025 with a buffer on the first 5% of losses. In early April it was down {{pct one_term/low@1}}. A holder watching the price would have concluded the buffer had failed. On the last day the index was down {{pct one_term/index@1}} and the fund {{pct one_term/fund@1}}.

## How much shows early

Before the last day the options still have time value, so only part of a claim appears in the price. For a one-year first-10% buffer at today's volatility:

{{recognised_table}}

With the index down 10% and nine months to run, the fund itself would be down about {{pct recognised_10_9@1}}. The cover arrives with time, as a discount bond's price does. The table holds volatility still. In a real fall it tends to rise, which changes the figures along the way and not the last row.

## Buying part way through

Terms belong to the start date, not the buyer. At the midpoint of a one-year term the index has been above its starting level {{pct part_way/index_above_start@0}} of the time, and in those cases by a median of {{pct part_way/median_gap_when_above@0}} of its value. A buyer that day carries that much loss before the cover begins, and has less of the cap left to earn.

## Ladders

The stated terms describe a single contract, but {{count ladder}} of the {{count all}} funds are ladders. To see what that changes, we simulate twelve one-year contracts, one renewing each month at the model's fair cap, and compare a year in the ladder with a year in one contract held to term. No fees are taken from either.

{{ladder_table}}

![In years the index fell, ladder results scatter around the single contract's outcome line, mostly within a few points.](figures/5-ladder-and-term.svg)

On average the ladder absorbed about what the single contract did. We expected it to do worse. What it gives up is certainty: in one down year out of ten a first-10% ladder finished at least {{pts_abs ladder/first 10%/gap_low}} behind the single contract, and in one out of ten at least {{pts_abs ladder/first 10%/gap_high}} ahead.

The simulation can be checked against real funds. After the 0.95% fee, monthly returns of the simulated first-10% ladder had a correlation of {{num real_ladder/0/correlation@3}} with BUFR over {{int real_ladder/0/months}} months, and earned {{pct real_ladder/0/model_per_year@1}} a year against BUFR's {{pct real_ladder/0/actual_per_year@1}}. For the 5% to 30% ladder and BUFD the correlation was {{num real_ladder/1/correlation@3}}, with {{pct real_ladder/1/model_per_year@1}} against {{pct real_ladder/1/actual_per_year@1}}.

So the adviser's remark needs one amendment. For a single-date fund, the end of the term is when the contract can be judged. For a ladder there is no such day, and the fair test is an average over several years.

Next: [Discussion](7-discussion.md)
