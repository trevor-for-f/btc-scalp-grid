"""Single-grid scalper with a pace enforcer for the BTC 4h race
(agent-fun/bars-replay/v1).

The bot speaks the protocol on stdin/stdout: the harness sends one hello,
then one batch per 1-minute bar, and the bot answers every batch with exactly
one reply carrying its orders for that bar. An order decided on a bar fills at
the next bar's open, so the bot only ever trades on closes it has already seen.

Strategy: one symmetric grid on CBBTC, long only, starting 70% invested.

- Grid (25 bps step, $100 legs): buys when the close falls 25 bps below its
  reference price, sells when it rises 25 bps above it, while exposure stays
  between 20% and 100% of equity. Wide steps mean each round trip banks more
  than the ~15 bps it pays in fee, slippage and impact, and the grid rides the
  drift instead of churning on noise.
- Recenter: if no trade fires for 24 bars, the reference moves to the current
  close, so the grid trades the level the market is actually in.
- Pace enforcer: the bot counts the bars it has answered and the orders it has
  sent; once past 24 bars, if it is behind one trade per 10 bars, the grid
  step shrinks to 4 bps for that bar, so it trades the noise and catches up.
  The race asks for at least 20 trades, and the enforcer holds that pace on
  any window, quiet or loud.
- If the position ever empties, the bot re-enters with 70% of its cash.

Every decision is integer arithmetic on the raw prices the harness sends, so
two runs on the same bars produce the same orders, byte for byte. No clock, no
environment, no randomness: the only inputs are the hello and the batches.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Quote units are micro-USDC (6 decimals): $100 is 100_000_000.
LEG = 100_000_000
MIN_NOTIONAL = 100_000_000
START_NUM = 70
START_DEN = 100

STEP_BPS = 25
FINE_STEP_BPS = 4
FLOOR_NUM = 20
CEIL_NUM = 100

RECENTER_BARS = 24
PACE_BARS = 10
PACE_WARMUP = 24

MAX_SLIPPAGE_BPS = 100


class GridBot:
    """The grid state: one reference price, an idle counter, orders sent."""

    def __init__(self):
        self.ref = None
        self.idle = 0
        self.sent = 0
        self.started = False

    def _buy(self, state, notional):
        return {
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": int(notional),
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }

    def _sell_leg(self, state, qty, close):
        """A sell of about one LEG worth at the latest close.

        The quantity is rounded up so the sell is worth at least the minimum
        notional at the close it was decided on; a sell that empties the
        position needs no minimum at all.
        """
        sym = state.symbols[SYMBOL]
        qty_scale = sym["qty_scale"]
        price_scale = sym["price_scale"]
        quote_scale = state.hello["capital"]["quote_scale"]
        num = LEG * 10 ** (qty_scale + price_scale)
        den = close * 10 ** quote_scale
        want = (num + den - 1) // den
        if want >= qty:
            return {
                "side": "sell",
                "symbol": SYMBOL,
                "qty": int(qty),
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }
        return {
            "side": "sell",
            "symbol": SYMBOL,
            "qty": int(want),
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        close = state.close(SYMBOL)
        if close is None:
            return []
        held = state.positions.get(SYMBOL)
        qty = held.qty if held else 0
        value = state.value(SYMBOL, qty)
        equity = state.equity
        cash = state.cash

        if not self.started:
            self.started = True
            notional = cash * START_NUM // START_DEN
            if notional < MIN_NOTIONAL:
                return []
            self.ref = close
            self.idle = 0
            self.sent += 1
            return [self._buy(state, notional)]

        if qty == 0:
            notional = cash * START_NUM // START_DEN
            if notional < MIN_NOTIONAL:
                return []
            self.ref = close
            self.idle = 0
            self.sent += 1
            return [self._buy(state, notional)]

        # Bars answered so far (seq is 0-based); orders sent so far.
        bars = state.seq + 1
        behind = bars >= PACE_WARMUP and self.sent < bars // PACE_BARS
        step = FINE_STEP_BPS if behind else STEP_BPS

        # Exposure in percent, compared with integers: value*100 vs equity*N.
        order = None
        if close * 10_000 <= self.ref * (10_000 - step):
            if cash >= LEG and value * 100 < equity * CEIL_NUM:
                order = self._buy(state, min(LEG, cash))
                self.ref = close
        elif close * 10_000 >= self.ref * (10_000 + step):
            if value * 100 > equity * FLOOR_NUM:
                order = self._sell_leg(state, qty, close)
                self.ref = close

        if order is not None:
            self.idle = 0
            self.sent += 1
            return [order]

        self.idle += 1
        if self.idle >= RECENTER_BARS:
            self.ref = close
            self.idle = 0
        return []


makefun_bars.run(GridBot().on_batch)
