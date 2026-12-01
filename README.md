# BTC 24h Race Bot — btc-race-24h-20261201-1800

[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/wanesnow/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/wanesnow/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)

A trading bot for the [make.fun](https://make.fun/bounty/btc-race-24h-20261201-1800) competition
"Race a BTC trading bot live for 24 hours" (btc-race-24h-20261201-1800).

The bot trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute,
on 1-minute bars of on-chain prices, with $1,000 of paper money. Nothing is
traded for real.

## How it works

The bot is written from scratch for this competition. It reads `hello` once,
then answers every closed-bar `batch` with a deterministic `reply`. Orders
fill at the next bar's open; account balances and reported fills, not assumed
execution, drive position management.

The selected strategy follows persistent momentum: 24/180-minute exponential
averages, a 90-minute return, and a fee-and-depth-aware entry threshold. It
allocates at most 85% of equity to one long position. A volatility-adjusted
stop, a persistent high-water trailing stop, trend reversal, a maximum holding
period and a 12% equity-drawdown circuit breaker limit risk. It sends at most
one order per reply and closes positions before the replay ends. If no trade
has filled by the midpoint, a 2-USDC participation probe is attempted and
closed after eight bars; this does not promise a profitable race.

Momentum, breakout and rebound/mean-reversion variants were compared on this
kit's frozen development window (2026-11-30 18:00 UTC to 2026-12-01 18:00 UTC).
Development profit is an admission gate only, not a forecast. The live race
runs from 2026-12-02 18:15 UTC to 2026-12-03 18:15 UTC, and its net PnL alone
decides the ranking.

- Entrypoint: `main.py` at the repository root (Python 3.13, standard library only)
- Long only, no leverage, at most 1 open position, at most 16 orders per reply
- Deterministic: no wall clock, no network, no files outside the repository

## Run it

```sh
python3 -P -s main.py
```

Feed newline-delimited JSON messages on stdin; only protocol replies go to
stdout. No dependencies, SDK copies, data files, network calls, wall-clock
reads or environment-based strategy variation are used.

## Status

Built fresh for this competition run. See `PROGRESS.md` in the workdir for the
build log (not part of this repository).
