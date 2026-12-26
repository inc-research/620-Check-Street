# What is the buffer worth?

**Pricing the insurance inside options-based ETFs that are held to term**

620 Check Street · Working paper, version {{version}} · {{date}}

## Abstract

Buffer ETFs work like a bond in one respect. Their terms are set on the first day and apply on the last, and in between the price can sit well away from both. We treat the buffer as an insurance contract with a start date, an end date and a claim, and ask what it is worth. We read {{int validation/contracts}} outcome periods from SEC filings and find that a standard option model with two fitted settings reproduces the caps the funds stated, missing by {{pts validation/miss_3m@2}} on three-month contracts and {{pts validation/miss_12m@2}} on one-year contracts. We then price six kinds of buffer in every month since 1990 and compare each premium with what the buffer went on to pay.

A one-year buffer on the first 10% of losses cost {{usd cost/12/first 10%/premium}} per $100 on average and paid back {{usd cost/12/first 10%/claim}}, or {{cents cost/12/first 10%/back_per_dollar}} on the dollar. Since 1928 the index has ended a one-year term lower {{pct frequency/12/first 10%/paid@0}} of the time, and past a 10% buffer {{pct frequency/12/first 10%/used_up@0}} of the time. Against that longer record, which includes the Depression, today's price is close to what claims have averaged. What a buffer is worth therefore depends mostly on which history a buyer thinks they are insuring against.

## Main findings

1. **Held to term, the funds did what they said.** All {{int scorecard/with_price}} matured contracts with a full price record finished within {{pts scorecard/gap_worst@2}} of the stated outcome. The average shortfall matches their fees. See [Holding to term](6-holding-to-term.md).
2. **The insurance costs more than it has paid.** Every buffer studied returned between {{range_back 12}} on the dollar on one-year terms since 1990. See [What the insurance costs](5-what-it-costs.md).
3. **A fright is not always a claim.** The index fell more than 10% at some point in {{pct scares/12/10%/share_of_terms@0}} of one-year terms. In {{pct scares/12/10%/ended_above_start@0}} of those it finished above where it began, and the buffer owed nothing. Over three months only {{pct scares/3/10%/ended_above_start@0}} did. See [When the insurance pays](4-when-it-pays.md).
4. **A ladder gives the average, not the promise.** {{Count ladder}} of the {{count all}} funds here hold many contracts with staggered end dates, so there is no day on which their stated terms apply to the whole fund. In a simulation, ladders absorbed about as much on average as a single contract held to term, but any one year could land a couple of points either side. See [Holding to term](6-holding-to-term.md).
5. **The first losses are the dear ones to insure.** After fees, holding fewer stocks and more Treasury bills beat a first-10% buffer by {{pts holding_less/first 10%/same_bad_years/difference}} a year with equally bad worst years. For the deep and full buffers the difference could not be told from zero. See [Discussion](7-discussion.md).

![Two bars for each of six buffers. In every case the average premium since 1990 is more than twice the average claim.](figures/2-premiums-and-claims.svg)

## How to read this

The paper runs in order from [1. Introduction](1-introduction.md) to [8. References](8-references.md). To look up one fund, go to the [price list](appendix/a-price-list.md). To check a number, go to [Reproducing this paper](appendix/c-reproducing.md).

> [!NOTE]
> This paper describes what happened and what contracts cost. It is not advice, and past frequencies are not forecasts.
