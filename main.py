"""Pump.fun replay bot: small breakout trades, out before the dump.

Protocol agent-fun/replay/v2. Ten SOL of paper capital, five positions
at most, orders capped at 1% of real reserve, 20 distinct mints needed.
This variant waits for a curve to break to a fresh high on accelerating
buy volume from many wallets, risks about 0.12 SOL per idea, and takes
a modest profit or a small loss quickly: on bonding curves the first
violent reversal usually decides the trade, so holding for a moonshot
mostly donates the round-trip fees back.
"""

import json
import sys
from collections import deque

SOL = 1_000_000_000


class Curve:
    __slots__ = ("born", "open_price", "price", "high", "reserve", "count",
                 "wallets", "flow", "creator", "creator_left", "seen")

    def __init__(self, slot, price, reserve, creator):
        self.born = slot
        self.open_price = price
        self.price = price
        self.high = price
        self.reserve = reserve
        self.count = 0
        self.wallets = set()
        self.flow = deque(maxlen=36)
        self.creator = creator
        self.creator_left = False
        self.seen = slot


class Trader:
    def __init__(self):
        self.curves = {}
        self.traded = set()
        self.waiting = set()
        self.bought_at = {}
        self.bought_price = {}
        self.best_price = {}
        self.serial = 0
        self.first_slot = None

    def ingest(self, ev):
        mint = ev["mint"]
        slot = int(ev.get("slot") or 0)
        if ev["event"] == "CreateEvent":
            if mint not in self.curves:
                tokens = int(ev["virtual_token_reserves"]) or 1
                self.curves[mint] = Curve(
                    slot, int(ev["virtual_sol_reserves"]) / tokens,
                    int(ev["real_sol_reserves"]), ev.get("creator"))
            return
        if ev["event"] != "TradeEvent":
            return
        tokens = int(ev["virtual_token_reserves"]) or 1
        price = int(ev["virtual_sol_reserves"]) / tokens
        curve = self.curves.get(mint)
        if curve is None:
            curve = Curve(slot, price, int(ev["real_sol_reserves"]),
                          ev.get("creator"))
            self.curves[mint] = curve
        curve.price = price
        curve.high = max(curve.high, price)
        curve.reserve = int(ev["real_sol_reserves"])
        curve.count += 1
        curve.seen = slot
        if ev["is_buy"]:
            curve.wallets.add(ev["user"])
        elif ev["user"] == curve.creator:
            curve.creator_left = True
        curve.flow.append(int(ev["sol_amount"]) if ev["is_buy"]
                          else -int(ev["sol_amount"]))

    def breakout(self, mint, slot):
        c = self.curves[mint]
        if mint in self.traded or mint in self.waiting or c.creator_left:
            return False
        if not (40 <= slot - c.born <= 7200):
            return False
        if not (8 * SOL <= c.reserve <= 55 * SOL):
            return False
        # If four hours pass short of the 20-mint guardrail, loosen the
        # confirmation counts a little rather than fail the gate outright.
        hungry = (self.first_slot is not None
                  and slot - self.first_slot > 36000
                  and len(self.traded) < 20)
        if c.count < (9 if hungry else 14):
            return False
        if len(c.wallets) < (5 if hungry else 8) or c.open_price <= 0:
            return False
        run = c.price / c.open_price - 1.0
        if not ((0.10 if hungry else 0.18) <= run <= 0.85):
            return False
        if c.price < 0.97 * c.high:  # must still be at the breakout
            return False
        flow = list(c.flow)
        recent = flow[-12:]
        earlier = flow[-24:-12]
        buy_recent = sum(x for x in recent if x > 0)
        sell_recent = -sum(x for x in recent if x < 0)
        buy_earlier = sum(x for x in earlier if x > 0)
        if buy_recent < SOL * 3 // 4:
            return False
        if buy_recent < 3 * max(1, sell_recent):
            return False
        if earlier and buy_recent < buy_earlier:
            return False
        return True

    def act(self, msg):
        slot = int(msg["slot"])
        if self.first_slot is None:
            self.first_slot = slot
        for ev in msg["events"]:
            self.ingest(ev)
        for fill in msg["fills"]:
            self.waiting.discard(fill["mint"])
            if fill["status"] == "filled" and fill["side"] == "buy":
                self.traded.add(fill["mint"])
                self.bought_at[fill["mint"]] = slot
                curve = self.curves.get(fill["mint"])
                if curve:
                    self.bought_price[fill["mint"]] = curve.price
                    self.best_price[fill["mint"]] = curve.price
        cash = int(msg["account"]["cash_lamports"])
        held = {p["mint"]: int(p["token_amount"])
                for p in msg["account"]["positions"]
                if int(p["token_amount"]) > 0}
        orders = []
        for mint in sorted(held):
            if mint in self.waiting:
                continue
            curve = self.curves.get(mint)
            entry = self.bought_price.get(mint)
            if curve is None or not entry:
                continue
            self.best_price[mint] = max(self.best_price.get(mint, entry),
                                        curve.price)
            gain = curve.price / entry - 1.0
            fade = curve.price / self.best_price[mint] - 1.0
            age = slot - self.bought_at.get(mint, slot)
            flow = list(curve.flow)[-10:]
            dumping = (-sum(x for x in flow if x < 0)
                       > 2 * sum(x for x in flow if x > 0) + SOL // 5)
            if gain >= 0.24 or gain <= -0.12 or fade <= -0.11 or age > 1500 \
                    or (age > 200 and dumping):
                self.serial += 1
                self.waiting.add(mint)
                orders.append({"side": "sell",
                               "client_id": f"x{self.serial}", "mint": mint,
                               "token_amount": str(held[mint]),
                               "max_slippage_bps": 900})
        if orders:
            return orders
        slots_free = 5 - len(held) - len(self.waiting)
        if slots_free <= 0:
            return orders
        ranked = []
        for mint, curve in self.curves.items():
            if self.breakout(mint, slot):
                ranked.append((len(curve.wallets) + curve.reserve / SOL, mint))
        ranked.sort(reverse=True)
        for _, mint in ranked[:slots_free]:
            reserve = self.curves[mint].reserve
            size = min(120_000_000, int(reserve * 0.008), cash // 10)
            if size < 20_000_000:
                continue
            self.serial += 1
            self.waiting.add(mint)
            cash -= size
            orders.append({"side": "buy", "client_id": f"y{self.serial}",
                           "mint": mint, "quote_lamports": str(size),
                           "max_slippage_bps": 700})
        return orders


def main():
    trader = Trader()
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        msg = json.loads(raw)
        if msg.get("type") == "batch":
            sys.stdout.write(json.dumps(
                {"type": "reply", "seq": msg["seq"],
                 "orders": trader.act(msg)}, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif msg.get("type") == "done":
            return


if __name__ == "__main__":
    main()
