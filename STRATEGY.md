# BTC Ledger — Strategy

## Goal
Maximise `score = final BTC x (1 - worst drawdown)`. Protecting drawdown matters
as much as gaining BTC, because the score multiplies the two.

## Idea
Crypto/BTC ratios spend most of the time flat and choppy, then move in a
fast trend. Trading every candle (like the baseline momentum bot) pays the
0.3% fee on every round trip and loses to whipsaw. This bot trades rarely:

- **Stay in BTC while flat.** No position is opened unless the price makes a
  genuine breakout.
- **Buy the breakout.** Per asset (ETH, SOL, RAY), buy 30% of total holdings
  when the close breaks above the highest close of the last 32 candles
  (8 hours) by at least 0.5%.
- **Cut losers fast.** Sell 100% when the close falls 3.0% below the peak
  since entry (trailing stop), or below the lowest close of the last
  24 candles (trend broken).
- **Cap exposure.** One position per asset, 30% each, so at most ~90% is ever
  invested and a single asset cannot sink the whole account.
- **No late buys.** No buys after an asset has seen 260 closes; a late buy
  has no time to profit before the forced closing sale.

## Practice result (dev window 1–4 Dec 2026, 288 steps)
- Final BTC: **1.040 BTC** (from 1.000 BTC)
- Worst drawdown: **1.67%**
- Score: **1.023 BTC** (final x (1 - drawdown))
- Filled trades: **8**
- Baseline momentum bot on the same window: final 0.788 BTC, drawdown 21.2%,
  score 0.621 BTC, 440 trades.

Practice scores do not count toward the final. The final window (11–14 Dec)
is different data, so this bot is deliberately simple and not fitted to
exact practice prices: a 32-candle breakout, a 0.5% filter, and a 3% trailing
stop are robust trend rules, not tuned thresholds.

## Determinism
No randomness, no network, no clock. All price comparisons use exact
integers (pBTC). The same candles always give the same decisions, so the
two grading runs match.
