"""Solana hourly bars bot: slow momentum rotation, capital first.

Protocol agent-fun/bars-replay/v1: newline JSON in (hello, batch, done),
one reply per batch out. Orders fill at the next bar's open, so the bot
rebalances only every six bars and never stacks pending orders.

Strategy: rank the seven symbols by 6h/18h momentum per unit of hourly
volatility, hold the best three at about 24% of equity each while their
18h trend is positive, sit in cash when nothing trends up, and cut any
position that falls 8% below its average cost. Slow rotation keeps the
15 bps round-trip cost small against hourly moves, and three 24% slots
stay inside the 25% per-symbol cap while keeping real market exposure.
"""

import json
import math
import sys

REBALANCE_EVERY = 6
TARGET_WEIGHT = 0.24
MAX_HOLDINGS = 3
STOP_LOSS = 0.08
MIN_HISTORY = 19


class Bot:
    def __init__(self):
        self.symbols = []
        self.scales = {}
        self.closes = {}
        self.bar = -1
        self.last_rebalance = -REBALANCE_EVERY
        self.order_no = 0

    def on_hello(self, msg):
        for entry in msg["symbols"]:
            name = entry["symbol"]
            self.symbols.append(name)
            self.scales[name] = (entry["price_scale"], entry["qty_scale"])
            self.closes[name] = []

    def score(self, name):
        """Momentum per unit volatility, or None if trend is down."""
        hist = self.closes[name]
        if len(hist) < MIN_HISTORY or hist[-1] <= 0:
            return None
        ret6 = hist[-1] / hist[-7] - 1.0
        ret18 = hist[-1] / hist[-19] - 1.0
        if ret18 <= 0.0:
            return None
        rets = [hist[i] / hist[i - 1] - 1.0
                for i in range(len(hist) - 18, len(hist)) if hist[i - 1] > 0]
        mean = sum(rets) / len(rets)
        var = sum((r - mean) ** 2 for r in rets) / len(rets)
        vol = math.sqrt(var) + 0.002
        return (0.6 * ret6 + 0.4 * ret18) / vol

    def position_value(self, name, qty_units):
        price_scale, qty_scale = self.scales[name]
        price = self.closes[name][-1] if self.closes[name] else 0
        return qty_units * price / (10 ** (price_scale + qty_scale - 6))

    def decide(self, msg):
        self.bar += 1
        for bar in msg["bars"]:
            self.closes[bar["symbol"]].append(int(bar["c"]))
        account = msg["account"]
        equity = int(account["equity_quote_units"])
        cash = int(account["cash_quote_units"])
        held = {p["symbol"]: p for p in account["positions"]
                if int(p["qty"]) > 0}
        orders = []

        def sell(name, qty_units):
            self.order_no += 1
            orders.append({
                "side": "sell",
                "client_id": f"s{self.order_no}",
                "symbol": name,
                "qty": str(int(qty_units)),
                "max_slippage_bps": 60,
            })

        # Stop-loss first, every bar, regardless of the rebalance clock.
        stopped = set()
        for name, pos in sorted(held.items()):
            qty = int(pos["qty"])
            cost = int(pos["cost_quote_units"])
            if cost > 0 and self.position_value(name, qty) < cost * (1 - STOP_LOSS):
                sell(name, qty)
                stopped.add(name)
        if stopped:
            return orders
        if self.bar - self.last_rebalance < REBALANCE_EVERY:
            return orders
        if any(len(self.closes[s]) < MIN_HISTORY for s in self.symbols):
            return orders
        self.last_rebalance = self.bar

        scored = {}
        for name in self.symbols:
            value = self.score(name)
            if value is not None:
                # Incumbents get a small bonus: swapping a holding costs
                # two fills, so a challenger must win clearly, not narrowly.
                scored[name] = value * (1.25 if name in held else 1.0)
        ranked = sorted(((v, s) for s, v in scored.items()), reverse=True)
        targets = {name for _, name in ranked[:MAX_HOLDINGS]}
        for name, pos in sorted(held.items()):
            if name not in targets:
                sell(name, int(pos["qty"]))
        if orders:
            # Let sells fill at the next open, then buy replacements two
            # bars later instead of sitting in cash for a full cycle.
            self.last_rebalance = self.bar - REBALANCE_EVERY + 2
            return orders
        target_value = equity * TARGET_WEIGHT
        for _, name in ranked[:MAX_HOLDINGS]:
            current = 0.0
            if name in held:
                current = self.position_value(name, int(held[name]["qty"]))
            want = int(target_value - current)
            want = min(want, cash - equity // 20)
            if want >= 2_000_000:  # at least 2 USDC, above the 1 USDC floor
                self.order_no += 1
                orders.append({
                    "side": "buy",
                    "client_id": f"b{self.order_no}",
                    "symbol": name,
                    "notional_quote_units": str(want),
                    "max_slippage_bps": 60,
                })
                cash -= want
        return orders


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot.on_hello(msg)
        elif kind == "batch":
            orders = bot.decide(msg)
            reply = {"type": "reply", "seq": msg["seq"], "orders": orders}
            out.write(json.dumps(reply, separators=(",", ":")) + "\n")
            out.flush()
        elif kind == "done":
            break


if __name__ == "__main__":
    main()
