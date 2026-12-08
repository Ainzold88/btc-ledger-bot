# BTC Ledger bot: Donchian breakout trend-following, in Python 3.12/3.13 stdlib only.
#
# Strategy (see STRATEGY.md):
# - Per asset (ETH, SOL, RAY vs BTC), keep the history of BTC-quoted closes.
# - Buy 30% of total holdings when the close breaks above the highest close
#   of the last 32 candles by at least 0.5%, i.e. a genuine 8-hour breakout,
#   not flat chop. This keeps the bot mostly in BTC while the market is flat.
# - Sell 100% when the close falls 3.0% below the peak since entry (trailing
#   stop) or below the lowest close of the last 24 candles (trend broken).
# - No buys in the last 28 steps: a late buy has no time to profit and only
#   pays the 0.3% fee at the forced closing sale.
# - Revision note: the trailing stop and trend-break exit are deliberately
#   separate — the stop protects a single position, the trend exit protects
#   against a slow reversal that never hits the 3% stop in one move.
# - One position per asset, at most 30% per asset, so total exposure is capped
#   and the worst drawdown stays shallow. Score = final BTC x (1 - drawdown),
#   so protecting drawdown matters as much as gaining.
# - Deterministic: no randomness, no network, no time, no floats in decisions
#   except for the breakout/stop ratios computed from integer prices.
# - Protocol (agent-fun/btc-ledger/v1): one JSON line in per candle, exactly
#   one JSON decision line out, flushed, until stdin closes, then exit.
#   Input:  {"asset":"ETH","t":<ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#   Output: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}, N 20..100
#   Prices are integer strings in pBTC per whole unit. All comparisons use
#   Python ints (exact), ratios use integer cross-multiplication where possible.
import json
import sys

STEP_MS = 15 * 60_000
LOOKBACK = 32          # candles for breakout high (8 hours)
BREAK_NUM = 1005       # buy when close * 1000 > prior_max * 1005  (0.5% above)
BUY_PCT = 30
STOP_NUM = 97          # sell when close * 100 < peak * 97  (3.0% below peak)
EXIT_LOOK = 24         # candles for trend-break low (6 hours)
LAST_BUY_LEN = 260     # no buys once an asset has seen 260 closes

hist = {}      # asset -> list[int] closes, in order seen
held = {}      # asset -> bool
pending = {}   # asset -> (side, t) of the order decided on its last line
peak = {}      # asset -> int peak close since entry

def decide(line):
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return {"action": "hold"}
    if not isinstance(c, dict):
        return {"action": "hold"}
    asset, t = c.get("asset"), c.get("t")
    close_s = c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return {"action": "hold"}
    if not (isinstance(close_s, str) and close_s.isascii() and close_s.isdigit()):
        return {"action": "hold"}
    if len(close_s) > 20:
        return {"action": "hold"}
    cc = int(close_s)
    # The order decided on this asset's previous line filled at this candle's
    # open only when this is the very next step.
    if asset in pending:
        side, pt = pending[asset]
        if t == pt + STEP_MS:
            held[asset] = (side == "buy")
            if side == "buy":
                peak[asset] = cc
        del pending[asset]
    h = hist.setdefault(asset, [])
    if len(h) >= LOOKBACK:
        prior_max = max(h[-LOOKBACK:])
        prior_min = min(h[-EXIT_LOOK:])
        if held.get(asset, False):
            if cc > peak.get(asset, cc):
                peak[asset] = cc
            # Trailing stop: 3% below peak, or trend broken below recent low.
            if cc * 100 < peak[asset] * STOP_NUM or cc < prior_min:
                pending[asset] = ("sell", t)
                return {"action": "sell", "pct": 100}
        else:
            if len(h) < LAST_BUY_LEN and cc * 1000 > prior_max * BREAK_NUM:
                pending[asset] = ("buy", t)
                return {"action": "buy", "pct": BUY_PCT}
    h.append(cc)
    return {"action": "hold"}

def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()

main()
