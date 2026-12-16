"""Pump.fun 6h paper bot: buy confirmed early momentum, exit fast.

Protocol agent-fun/replay/v2, newline JSON. Capital is 10 SOL, at most
five open positions, an order may not exceed 1% of a curve's real SOL
reserve, and the guardrails ask for 20 distinct mints with drawdown
under 50%. Round-trip fees are roughly 2.5% plus transaction fees, so
this bot trades small (about 0.2 SOL), only where many distinct buyers
are already pushing price up through a curve with real liquidity, and
it leaves on a fixed profit, a fixed loss, a stall, or a sell wave.
"""

import json
import sys
from collections import deque

SOL = 1_000_000_000
MAX_POSITIONS = 5
TARGET_DISTINCT = 24


class Mint:
    __slots__ = ("first_slot", "first_price", "price", "reserve", "trades",
                 "buyers", "sellers", "buy_sol", "sell_sol", "recent",
                 "last_slot", "creator", "creator_sold")

    def __init__(self, slot, price, reserve, creator):
        self.first_slot = slot
        self.first_price = price
        self.price = price
        self.reserve = reserve
        self.trades = 0
        self.buyers = set()
        self.sellers = set()
        self.buy_sol = 0
        self.sell_sol = 0
        self.recent = deque(maxlen=24)  # (is_buy, lamports)
        self.last_slot = slot
        self.creator = creator
        self.creator_sold = False


class Bot:
    def __init__(self):
        self.mints = {}
        self.bought = set()
        self.pending = set()
        self.entry_slot = {}
        self.entry_price = {}
        self.peak_price = {}
        self.order_no = 0
        self.start_slot = None

    def observe(self, event):
        mint = event["mint"]
        slot = int(event.get("slot") or 0)
        if event["event"] == "CreateEvent":
            if mint not in self.mints:
                vt = int(event["virtual_token_reserves"]) or 1
                vs = int(event["virtual_sol_reserves"])
                self.mints[mint] = Mint(slot, vs / vt,
                                        int(event["real_sol_reserves"]),
                                        event.get("creator"))
            return
        if event["event"] != "TradeEvent":
            return
        vt = int(event["virtual_token_reserves"]) or 1
        vs = int(event["virtual_sol_reserves"])
        state = self.mints.get(mint)
        if state is None:
            state = Mint(slot, vs / vt, int(event["real_sol_reserves"]),
                         event.get("creator"))
            self.mints[mint] = state
        state.price = vs / vt
        state.reserve = int(event["real_sol_reserves"])
        state.trades += 1
        state.last_slot = slot
        amount = int(event["sol_amount"])
        if event["is_buy"]:
            state.buyers.add(event["user"])
            state.buy_sol += amount
        else:
            state.sellers.add(event["user"])
            state.sell_sol += amount
            if event["user"] == state.creator:
                state.creator_sold = True
        state.recent.append((bool(event["is_buy"]), amount))

    def entry_ok(self, mint, slot):
        s = self.mints[mint]
        if mint in self.bought or mint in self.pending or s.creator_sold:
            return False
        age = slot - s.first_slot
        if age < 25 or age > 9000:
            return False
        if not (4 * SOL <= s.reserve <= 70 * SOL):
            return False
        if s.trades < 10 or len(s.buyers) < 6:
            return False
        if s.first_price <= 0:
            return False
        gain = s.price / s.first_price - 1.0
        if not (0.12 <= gain <= 1.10):
            return False
        recent_buy = sum(a for b, a in s.recent if b)
        recent_sell = sum(a for b, a in s.recent if not b)
        if recent_buy < 2 * max(1, recent_sell):
            return False
        if recent_buy < SOL // 2:
            return False
        # Late in the window with the distinct-mint guardrail unmet,
        # accept a little less confirmation rather than fail the gate.
        if self.start_slot is not None and slot - self.start_slot > 36000:
            return len(self.bought) < TARGET_DISTINCT or gain >= 0.2
        return True

    def decide(self, msg):
        slot = int(msg["slot"])
        if self.start_slot is None:
            self.start_slot = slot
        for event in msg["events"]:
            self.observe(event)
        for fill in msg["fills"]:
            self.pending.discard(fill["mint"])
            if fill["status"] == "filled" and fill["side"] == "buy":
                self.bought.add(fill["mint"])
                self.entry_slot[fill["mint"]] = slot
                state = self.mints.get(fill["mint"])
                if state:
                    self.entry_price[fill["mint"]] = state.price
                    self.peak_price[fill["mint"]] = state.price
        account = msg["account"]
        cash = int(account["cash_lamports"])
        held = {p["mint"]: p for p in account["positions"]
                if int(p["token_amount"]) > 0}
        if slot % 5000 < 50 and len(self.mints) > 4000:
            # Six hours of launches would otherwise grow without bound;
            # stale curves can no longer pass the age window anyway.
            self.mints = {m: s for m, s in self.mints.items()
                          if m in held or slot - s.last_slot <= 12000}
        orders = []

        def sell(mint, amount):
            self.order_no += 1
            self.pending.add(mint)
            orders.append({"side": "sell", "client_id": f"s{self.order_no}",
                           "mint": mint, "token_amount": str(int(amount)),
                           "max_slippage_bps": 800})

        for mint, pos in sorted(held.items()):
            if mint in self.pending:
                continue
            state = self.mints.get(mint)
            if state is None:
                continue
            entry = self.entry_price.get(mint, state.price)
            if entry <= 0:
                continue
            self.peak_price[mint] = max(self.peak_price.get(mint, entry),
                                        state.price)
            change = state.price / entry - 1.0
            from_peak = state.price / self.peak_price[mint] - 1.0
            held_slots = slot - self.entry_slot.get(mint, slot)
            recent_sell = sum(a for b, a in state.recent if not b)
            recent_buy = sum(a for b, a in state.recent if b)
            if (change >= 0.38 or change <= -0.18 or from_peak <= -0.16
                    or held_slots > 2400
                    or (held_slots > 300 and recent_sell > 2 * recent_buy
                        and recent_sell > SOL // 4)):
                sell(mint, int(pos["token_amount"]))
        if orders:
            return orders

        room = MAX_POSITIONS - len(held) - len(self.pending)
        if room <= 0 or cash < SOL // 2:
            return orders
        candidates = []
        for mint, state in self.mints.items():
            if self.entry_ok(mint, slot):
                strength = (len(state.buyers) * 2 + state.trades
                            + state.buy_sol / SOL)
                candidates.append((strength, mint))
        candidates.sort(reverse=True)
        for _, mint in candidates[:room]:
            state = self.mints[mint]
            size = min(220_000_000, int(state.reserve * 0.008),
                       cash // 8)
            if size < 20_000_000:
                continue
            self.order_no += 1
            self.pending.add(mint)
            cash -= size
            orders.append({"side": "buy", "client_id": f"b{self.order_no}",
                           "mint": mint, "quote_lamports": str(size),
                           "max_slippage_bps": 600})
        return orders


def main():
    bot = Bot()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("type") == "batch":
            reply = {"type": "reply", "seq": msg["seq"],
                     "orders": bot.decide(msg)}
            sys.stdout.write(json.dumps(reply, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif msg.get("type") == "done":
            break


if __name__ == "__main__":
    main()
