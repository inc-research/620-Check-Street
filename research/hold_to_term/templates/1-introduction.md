# 1. Introduction

An investor who buys a one-year buffer ETF on its first day knows two things. If the index falls by less than the buffer over the year, the loss is covered. If the index rises past the cap, the rest of the gain goes to someone else. Neither statement is about next Tuesday. Both are about the last day of the term.

This paper started from a registered investment adviser's remark that these funds are built to be held until their duration, the way a bond is held to maturity. The earlier work on this site measured how the funds moved from day to day. That is a fair question, but it is not the question the contract answers. A bond that trades at 94 halfway through its life has not broken its promise.

## The questions

1. How often would each buffer have paid, and how much, over terms of the lengths these funds use?
2. What set off the falls that made it pay?
3. What did the insurance cost, and how does that compare with what it paid?
4. How much depends on holding to the end of the term?

## The bond comparison, and where it stops

| | A bond held to maturity | A buffer held to term |
|---|---|---|
| Terms fixed at the start | Yes | Yes |
| Price moves in between | Yes, mostly with interest rates | Yes, with the index and expected volatility |
| Result known in advance | The amount | The rule, not the amount |
| What the holder relies on | The borrower | The options clearing house |
| At the end | Money comes back | The fund rolls into a new contract |
| Loss still possible at the end | Only on default | Yes, past the buffer |

Two of those rows matter most here. A buffer promises a rule, so its result still depends on the index. And nothing is repaid at the end: a holder who does nothing starts a new term, with a new cap set by that day's option prices.

## Why call it insurance

Treating a guarantee as a put option goes back to [Merton (1977)](8-references.md), who valued deposit insurance that way, and [Leland (1980)](8-references.md) asked who should want to buy such cover on a portfolio. The mapping is exact for a buffer:

| Insurance | Buffer ETF |
|---|---|
| Deductible | Loss before the buffer starts (none, or 5%) |
| Limit | Where the buffer stops |
| Policy term | Outcome period |
| Claim | The loss the buffer absorbs on the last day |
| Premium | Gains above the cap, plus dividends |

The premium is never billed. The fund raises it by selling the upside, which makes it easy to miss. Putting a number on it is the purpose of this paper.

Next: [The funds and their terms](2-the-funds.md)
