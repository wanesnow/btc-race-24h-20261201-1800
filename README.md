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

The bot is built fresh for this run. It reads one closed 1-minute bar at a
time (protocol `agent-fun/bars-replay/v1`), answers each batch with buy/sell
orders, and is graded on a frozen 24-hour dev window (2026-11-30 18:00 UTC →
2026-12-01 18:00 UTC). Only an entry that made money on the dev window races
live over the 24 hours starting 2026-12-02 18:15 UTC; ranking is by net PnL
on the race window only.

- Entrypoint: `main.py` at the repository root (Python 3.13, standard library only)
- Long only, no leverage, at most 1 open position, at most 16 orders per reply
- Deterministic: no wall clock, no network, no files outside the repository

## Status

Built fresh for this competition run. See `PROGRESS.md` in the workdir for the
build log (not part of this repository).
