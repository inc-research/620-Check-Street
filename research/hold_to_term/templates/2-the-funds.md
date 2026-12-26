# 2. The funds and their terms

The site follows {{count all}} funds. We read the terms of each one from its SEC filing where the filing states them. The bond comparison suits some much better than others.

{{structure_table}}

## One end date

{{Count term}} funds hold one contract at a time, so every share has the same last day. For these, "hold to term" has a plain meaning. Four are one-year full buffers from iShares, named for the month they renew. The rest run for about three months.

Three of these, from AllianceBernstein, can reset early if the market rises enough, so their end date can move.

## Ladders

{{Count ladder}} funds hold several contracts that end in different months. BUFR, for example, owns twelve one-year buffer funds, one renewing each month. This is the bond ladder fund to the other group's single bond. A holder always has some cover that is nearly new and some that is nearly finished, and **no date exists on which the whole fund's stated terms apply**. FT Vest's own fund page says BUFR does not itself provide a buffer; the funds inside it do.

## Floors

Three Innovator funds work the other way round. The holder keeps the first 10% of loss and the fund covers what lies beyond. This is catastrophe cover, where a buffer is first-dollar cover. The floors are staggered too.

## Neither

FGSI sells calls for income and states no level of cover. DBMF trades futures and holds no options. Neither can be priced as insurance, and neither appears in the results.

## The contracts that could be checked

Seven of the single-date funds file a supplement with the SEC at the start of each period, stating the dates, the buffer and the cap. We extracted {{int validation/contracts}} periods that began from July 2024 onwards. {{int scorecard/matured}} had matured by {{lastday}}. They are listed in [the contracts file](data/contracts.csv), each with a link to its filing.

> [!NOTE]
> For {{not_from_filing}}, the filing did not state the band in numbers. Where a secondary source gave one, we used it and marked it in the [price list](appendix/a-price-list.md). PSFF and HOLA have no band recorded.

Next: [Methods](3-methods.md)
