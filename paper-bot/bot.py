#!/usr/bin/env python3
"""Paper-trading bot. FAKE MONEY ONLY: it reads public prices and cannot place orders.

Keeps no saved state. Every run replays the same fixed rules over completed
hourly candles since START, so results match a bot that ran every hour.

  python3 bot.py                     report since START
  python3 bot.py --start 2026-07-01T00:00Z --end 2026-12-29T00:00Z   past test
"""
import argparse, json, time, urllib.request
from datetime import datetime, timedelta, timezone

START, END = "2026-12-29T19:00Z", "2027-06-29T19:00Z"
COINS = ["BTC-USD", "ETH-USD"]
CASH = 1000.0          # fake dollars, split evenly between coins
FEE = 0.006            # per side, assumed
SLIP = 0.0005          # per side, assumed
BREAKOUT, TREND = 24, 200   # hours
STOP, TARGET, MAX_HOLD = 0.02, 0.04, 24
H = 3600


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def candles(coin, a, b):
    """Completed hourly candles with open time in [a, b): (time, low, high, open, close)."""
    out = {}
    while a < b:
        e = min(a + 299 * H, b - H)
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        url = (f"https://api.exchange.coinbase.com/products/{coin}/candles"
               f"?granularity={H}&start={iso(a)}&end={iso(e)}")
        for n in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "paper-bot"})
                rows = json.load(urllib.request.urlopen(req, timeout=20))
                break
            except OSError:
                if n == 3:
                    raise
                time.sleep(2 ** n)
        for r in rows:
            if a <= r[0] <= e:
                out[r[0]] = tuple(r[:5])
        a = e + H
        time.sleep(0.15)
    return [out[t] for t in sorted(out)]


def simulate(coin, bars, start, cash):
    """Signal on a candle's close, fill at the next open. If one candle touches
    both stop and target, count the stop."""
    trades, pos, signal, first = [], None, False, None
    for i, (t, lo, hi, op, cl) in enumerate(bars):
        if t >= start:
            first = first or op
            if signal and not pos:
                px = op * (1 + SLIP)
                pos = dict(coin=coin, t=t, px=px, qty=cash / (px * (1 + FEE)), cost=cash)
                cash = 0.0
            if pos:
                stop, target = pos["px"] * (1 - STOP), pos["px"] * (1 + TARGET)
                why = None
                if lo <= stop:
                    out, why = min(op, stop), "stop"
                elif hi >= target:
                    out, why = max(op, target), "target"
                elif t + H - pos["t"] >= MAX_HOLD * H:
                    out, why = cl, "24h limit"
                if why:
                    cash = pos["qty"] * out * (1 - SLIP) * (1 - FEE)
                    trades.append(dict(coin=coin, opened=pos["t"], closed=t + H, buy=pos["px"],
                                       sell=out * (1 - SLIP), pnl=cash - pos["cost"], why=why))
                    pos = None
        signal = False
        if i >= TREND and t + H >= start and not pos:
            signal = (cl > max(b[2] for b in bars[i - BREAKOUT:i])
                      and cl > sum(b[4] for b in bars[i - TREND + 1:i + 1]) / TREND)
    last = bars[-1][4]
    value = cash + (pos["qty"] * last * (1 - SLIP) * (1 - FEE) if pos else 0)
    return trades, pos, value, last, (last / first if first else 1.0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default=START)
    p.add_argument("--end", default=END)
    a = p.parse_args()
    start, end, now = ts(a.start), ts(a.end), int(time.time())
    stop = min(end, now // H * H)
    ct = lambda t: (datetime.fromtimestamp(t, timezone.utc)).strftime("%b %d %H:%M UTC")
    trades, value, hold = [], 0.0, 0.0
    share = CASH / len(COINS)
    print(f"FAKE MONEY | {ct(start)} to {ct(stop)}" + (" | TEST FINISHED" if now >= end else ""))
    for c in COINS:
        bars = candles(c, start - (TREND + 10) * H, stop)
        if not bars or bars[-1][0] < stop - 3 * H:
            raise SystemExit(f"{c}: price data missing or stale, no report")
        tr, pos, v, last, growth = simulate(c, bars, start, share)
        trades += tr
        value += v
        hold += share * growth
        state = f"HOLDING since {ct(pos['t'])}, bought {pos['px']:,.2f}" if pos else "in cash"
        print(f"{c}: {last:,.2f} | {state} | worth ${v:,.2f}")
    wins = sum(t["pnl"] > 0 for t in trades)
    print(f"Account: ${value:,.2f} ({value / CASH - 1:+.2%}) | just holding the coins: "
          f"${hold:,.2f} ({hold / CASH - 1:+.2%})")
    print(f"Closed trades: {len(trades)} | wins: {wins}")
    recent = [t for t in sorted(trades, key=lambda t: t["closed"]) if t["closed"] > stop - 86400]
    print("Closed in the last 24h:" if recent else "No trades closed in the last 24h.")
    for t in recent:
        print(f"  {ct(t['closed'])} {t['coin']} {t['buy']:,.2f} -> {t['sell']:,.2f} ${t['pnl']:+.2f} ({t['why']})")


if __name__ == "__main__":
    main()
