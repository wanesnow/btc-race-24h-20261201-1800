import json
import sys
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Parameters:
    mode: str = "momentum"
    fast_period: int = 24
    slow_period: int = 180
    lookback: int = 90
    entry_edge: float = 0.0025
    exit_edge: float = 0.0004
    stop_loss: float = 0.009
    trailing_stop: float = 0.01
    take_profit: float = 0.0
    max_hold: int = 720
    cooldown: int = 24
    allocation_bps: int = 8500


class RaceBot:
    def __init__(self, hello, parameters=None):
        self.parameters = parameters or Parameters()
        asset = next(asset for asset in hello["symbols"] if asset["symbol"] == "CBBTC")
        self.symbol = asset["symbol"]
        self.price_scale = 10 ** asset["price_scale"]
        self.quantity_scale = 10 ** asset["qty_scale"]
        self.quote_scale = 10 ** hello["capital"]["quote_scale"]
        self.starting_cash = int(hello["capital"]["quote_units"])
        self.first_close = hello["first_close_ms"]
        self.minimum_order = int(hello["fees"]["min_notional_quote_units"])
        self.fee_rate = hello["fees"]["fee_bps"] / 10000
        self.slip_rate = hello["fees"]["slippage_bps"] / 10000
        self.weight_limit = hello["caps"]["max_weight_bps"]
        self.order_limit = hello["caps"]["max_orders_per_bar"]
        self.warmup_bars = hello.get("warmup_bars", 0)
        self.history = deque(maxlen=512)
        self.fast_average = None
        self.slow_average = None
        self.volatility = 0.0
        self.previous_close = None
        self.entry_index = None
        self.position_peak = 0.0
        self.last_exit = -10000
        self.last_order = 0
        self.filled_orders = 0
        self.equity_peak = self.starting_cash
        self.risk_halted = False
        self.probe_position = False

    def order(self, side, amount):
        self.last_order += 1
        order = {
            "side": side,
            "client_id": f"signal-{self.last_order}",
            "symbol": self.symbol,
            "max_slippage_bps": 150,
        }
        order["notional_quote_units" if side == "buy" else "qty"] = str(amount)
        return order

    def decide(self, batch):
        parameters = self.parameters
        index = (batch["t"] - self.first_close) // 60000
        for fill in batch["fills"]:
            if fill["symbol"] != self.symbol or fill["status"] != "filled":
                continue
            self.filled_orders += 1
            if fill["side"] == "buy":
                self.entry_index = index
                self.position_peak = int(fill["price"]) / self.price_scale
            else:
                self.entry_index = None
                self.position_peak = 0.0
                self.last_exit = index
                self.probe_position = False

        account = batch["account"]
        equity = int(account["equity_quote_units"])
        self.equity_peak = max(self.equity_peak, equity)
        if equity < self.equity_peak * 0.88:
            self.risk_halted = True
        bar = next((bar for bar in batch["bars"] if bar["symbol"] == self.symbol), None)
        if bar is None:
            return []
        close = int(bar["c"]) / self.price_scale
        if close <= 0:
            return []
        if self.previous_close is not None:
            true_range = max(
                int(bar["h"]) / self.price_scale - int(bar["l"]) / self.price_scale,
                abs(close - self.previous_close),
            ) / close
            self.volatility += (true_range - self.volatility) * 2 / 49
        self.previous_close = close
        if self.fast_average is None:
            self.fast_average = close
            self.slow_average = close
        else:
            self.fast_average += (close - self.fast_average) * 2 / (parameters.fast_period + 1)
            self.slow_average += (close - self.slow_average) * 2 / (parameters.slow_period + 1)
        prior = list(self.history)
        self.history.append(close)
        position = next(
            (position for position in account["positions"] if position["symbol"] == self.symbol),
            None,
        )
        quantity = int(position["qty"]) if position else 0
        if index >= 1439 or self.order_limit < 1:
            return []

        separation = self.fast_average / self.slow_average - 1
        if quantity:
            self.position_peak = max(self.position_peak, close)
            if self.entry_index is None:
                self.entry_index = index
            holding_bars = index - self.entry_index
            value = quantity * close * self.quote_scale / self.quantity_scale
            cost = int(position["cost_quote_units"])
            gain = value / max(cost, 1) - 1
            stop = max(parameters.stop_loss, min(0.02, self.volatility * 12))
            trail = max(parameters.trailing_stop, min(0.015, self.volatility * 8))
            emergency_exit = self.risk_halted or gain < -stop
            profit_exit = parameters.take_profit > 0 and gain > parameters.take_profit
            peak_gain = quantity * self.position_peak * self.quote_scale / self.quantity_scale / max(cost, 1) - 1
            trailing_exit = peak_gain > 0.003 and close < self.position_peak * (1 - trail)
            signal_exit = separation < -parameters.exit_edge
            if parameters.mode == "reversion":
                signal_exit = close >= self.slow_average * 0.999
            if parameters.mode == "breakout" and len(prior) >= parameters.lookback:
                signal_exit = close < min(prior[-max(12, parameters.lookback // 2):])
            probe_exit = self.probe_position and holding_bars >= 8
            timed_exit = holding_bars >= parameters.max_hold
            if emergency_exit or probe_exit or (
                holding_bars >= 8 and (profit_exit or trailing_exit or signal_exit or timed_exit)
            ) or index >= 1437:
                return [self.order("sell", quantity)]
            return []

        if self.risk_halted or index >= 1410 or index < self.warmup_bars:
            return []
        cash = int(account["cash_quote_units"])
        if cash < self.minimum_order:
            return []
        if self.filled_orders == 0 and index >= 720:
            self.probe_position = True
            return [self.order("buy", min(cash, max(self.minimum_order, 2 * self.quote_scale)))]
        if len(prior) < parameters.slow_period or index - self.last_exit < parameters.cooldown:
            return []
        recent = prior[-parameters.lookback:]
        momentum = close / recent[0] - 1
        allocation = min(parameters.allocation_bps, self.weight_limit)
        budget = min(cash, equity * allocation // 10000)
        depth = min(int(depth) for depth in bar["c_depth"])
        if depth <= 0 or budget < self.minimum_order:
            return []
        round_trip_cost = 2 * (self.fee_rate + self.slip_rate + budget / depth)
        if parameters.mode == "momentum":
            enter = (
                separation > parameters.entry_edge
                and momentum > round_trip_cost * 1.1
                and close > self.fast_average
                and momentum < 0.025
            )
        elif parameters.mode == "breakout":
            enter = (
                close > max(recent) * (1 + parameters.entry_edge)
                and separation > 0
                and momentum > round_trip_cost
            )
        else:
            deviation = close / self.slow_average - 1
            rebound = close / prior[-min(4, len(prior))] - 1
            enter = (
                deviation < -max(parameters.entry_edge, round_trip_cost * 1.8)
                and rebound > 0.0003
                and momentum > -0.015
            )
        return [self.order("buy", budget)] if enter else []


def main():
    bot = None
    for line in sys.stdin:
        message = json.loads(line)
        if message["type"] == "hello":
            bot = RaceBot(message)
        elif message["type"] == "batch":
            orders = bot.decide(message)
            reply = {"type": "reply", "seq": message["seq"], "orders": orders}
            print(json.dumps(reply, separators=(",", ":")), flush=True)
        elif message["type"] == "done":
            return


if __name__ == "__main__":
    main()
