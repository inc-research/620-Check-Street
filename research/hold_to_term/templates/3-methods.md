# 3. Methods

## What earlier work does

Four strands of research bear on the question.

**Pricing cover as an option.** [Black and Scholes (1973)](8-references.md) and [Merton (1973)](8-references.md) give the price of a put from the cost of replicating it. [Breeden and Litzenberger (1978)](8-references.md) show that option prices across strikes reveal what the market charges for each outcome. A buffer is a put bought at one strike and a put sold at a lower one.

**The same payoff in annuities.** Registered index-linked annuities carry similar buffers and caps. [Moenig (2022)](8-references.md) values them by splitting the payoff into options, which is the approach taken here.

**Options cost more than they pay.** [Bakshi and Kapadia (2003)](8-references.md) and [Carr and Wu (2009)](8-references.md) document that sellers of index options are paid for bearing volatility. [Bondarenko (2014)](8-references.md) finds that puts on the S&P 500 have been too expensive for a wide class of models to explain. Insurance markets show the same pattern: [Froot (2001)](8-references.md) finds catastrophe premiums high relative to expected losses.

**Evidence on buffer funds.** [Asness, Cao, Ilmanen and Villalon (2025)](8-references.md) argue that buffer funds do not hold up against simple mixes of stocks and cash. [García-Feijóo and Silverstein (2023)](8-references.md) find attractive risk-adjusted returns when the funds are bought at the reset. The two differ partly in what they compare against, which is why section 7 uses two comparisons.

What we add is a price checked against filed contract terms, set beside claims over the exact term.

## Measuring claims

We take the S&P 500 price index from {{firstday}} to {{lastday}}, {{int data/days}} trading days, and form every term of 3 and 12 months that starts at a month-end. Returns leave out dividends because the options do. For a buffer that starts at loss `a` and stops at loss `b`, the claim at the end of a term with return `R` is

```
claim = min( max( -R - a, 0 ), b - a )
```

Terms overlap, so neighbouring results are not independent. All ranges in this paper are 90% ranges from the stationary bootstrap of [Politis and Romano (1994)](8-references.md), resampling blocks that average three terms in length.

## Measuring the premium

The premium is the Black-Scholes-Merton price of the put spread. Its inputs on each date are:

- **Volatility.** The Cboe three-month volatility index from December 2007, and before that a figure built from the VIX. For one-year terms the level is carried forward by letting variance drift back towards its long-run average at a speed estimated from the two indexes.
- **Interest rate.** The three-month or one-year Treasury yield.
- **Dividends.** The past year's yield, from the gap between the total-return and price versions of the index.

A volatility index overstates the price of an at-the-money option, and lower strikes cost more than higher ones. Two settings handle this: a ratio that scales the index down, and a slope across strikes. **We do not assume them. We fit them to the caps the funds filed.**

## Checking the price

At the start of a term a fund must be worth what it costs. Buying the buffer and selling the upside have to balance, so a buffer's price implies a cap, and the cap is public. This gives a direct test.

![Filed caps against model caps for four groups of contracts. The points lie close to the line of equality from 3% to 11%.](figures/3-filed-and-model-caps.svg)

With a ratio of {{num validation/atm_ratio@2}} and a slope of {{volpts validation/skew}} volatility points for each 10% of strike at one year, the model misses the filed cap by {{pts validation/miss_3m@2}} on average for three-month contracts and {{pts validation/miss_12m@2}} for one-year contracts.

As a stricter test, we refitted on the {{int validation/fitted_before_2026/contracts}} contracts that began before 2026 and predicted the {{int validation/unseen_2026/contracts}} that began in 2026. The average miss on those was {{pct validation/unseen_2026/miss@2}}.

> [!WARNING]
> The settings are fitted to contracts from July 2024 to December 2026 and then applied back to 1990. If the shape of option prices differed in earlier decades, older premiums are off. Raising or lowering all volatility by 10% moves the one-year result for a first-10% buffer between {{cents sensitivity/1.1/first 10%}} and {{cents sensitivity/0.9/first 10%}} back on the dollar, so the main finding does not hang on it.

Because the settings are fitted to what funds achieved, the premium includes whatever the options desk charged. It leaves out the fund's own fee.

Next: [When the insurance pays](4-when-it-pays.md)
