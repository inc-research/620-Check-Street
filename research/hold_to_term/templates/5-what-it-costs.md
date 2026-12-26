# 5. What the insurance costs

## Since 1990

For every month from January 1990 we price each buffer, carry the premium forward to the end of the term at the Treasury rate, and compare it with the claim.

{{cost_table 12}}

![Two bars for each of six buffers. In every case the average premium since 1990 is more than twice the average claim.](figures/2-premiums-and-claims.svg)

One-year buffers returned between {{range_back 12}} on the dollar. Even the top of each range stays below a dollar.

Three-month buffers did better per dollar:

{{cost_table 3}}

But they must be bought four times a year. A first-10% buffer renewed every quarter lost {{netyear 3/first 10%}} per $100 a year after claims, against {{netyear 12/first 10%}} for the one-year version. The short contract covers a fresh 10% each quarter, so it pays more often and costs far more in total.

## Today

On {{asof}} the three-month volatility index stood at {{pctnum today/inputs_3/level@1}}. The VIX has averaged {{pctnum data/mean_vix@1}} since 1990. The table sets today's one-year price against three histories.

{{today_table}}

This is the central result of the paper. **The same contract at the same price looks poor or nearly fair depending on the record it is judged by.** Against the period since 1990, a first-10% buffer bought today would return {{cents today/bands/first 10%/12/back_since/1990}} on the dollar. Against the full record since 1928 it would return {{cents today/bands/first 10%/12/back_since/1928}}. More than half of the gap comes from the years before 1950.

An insurance buyer should recognise this. Fire cover also loses money on average, and nobody prices it only on years without fires. What the numbers can say is how much weight a buyer must put on a 1930s-sized event for the premium to be fair, and today that weight is a little more than its share of the last century.

The model price for each fund's own cover is in the [price list](appendix/a-price-list.md).

## What the matured contracts gave up

{{int scorecard/matured}} contracts had matured by {{lastday}}. Added up per $100 insured in each:

| | Total |
|---|---:|
| Claims paid | {{usd scorecard/claims_total}} |
| Gains above the cap given up | {{usd scorecard/gains_total}} |
| Dividends given up | {{usd scorecard/dividends_total}} |

Of these, {{int scorecard/paid}} paid a claim and {{int scorecard/capped}} hit their cap. This is two years of a strong market, so it shows how the trade works and is not evidence of its long-run price.

Next: [Holding to term](6-holding-to-term.md)
