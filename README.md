# btc-scalp-grid

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/trevor-for-f/btc-scalp-grid/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/trevor-for-f/btc-scalp-grid/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

Two-scale grid scalper for the make.fun BTC 4h race: a 25 bps symmetric grid on cbBTC 1-minute bars with a pace enforcer that holds at least one trade per 10 bars, so the race's 20-trade bar is met on any window. Long only, $100 legs, deterministic integer arithmetic throughout.

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 on stdin/stdout: the harness sends one hello, then one batch per 1-minute bar, and the bot answers every batch with exactly one reply carrying its orders. Orders decided on a bar fill at the next bar's open.

---

<sub>Entered on [make.fun](https://make.fun/?ref=94h0zb9b&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>
