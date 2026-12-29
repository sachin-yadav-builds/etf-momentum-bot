"""Shared trade simulation: used by both the backtest and the paper trader, so
the paper account follows exactly the rules that were tested."""
import math

from config import CASH_RATE, COSTS, ETFS


def trade_cost(ticker, side, value):
    c = COSTS
    exchange = value * c["exchange"]
    cost = c["brokerage_per_order"] + exchange
    cost += (c["brokerage_per_order"] + exchange) * c["gst"]
    if ticker in ETFS:
        cost += value * c["stt_etf_sell"] if side == "sell" else 0
    else:
        cost += value * c["stt_stock"]
    if side == "buy":
        cost += value * c["stamp_buy"]
    else:
        cost += c["dp_charge_per_sell"]
    return cost


class Account:
    def __init__(self, cash):
        self.cash = cash
        self.positions = {}     # ticker -> {"qty", "entry_i", "entry_px"}
        self.trades = []        # list of dicts
        self.costs_paid = 0.0

    def held(self):
        return {t: (p["entry_i"], p["entry_px"]) for t, p in self.positions.items()}

    def equity(self, prices):
        return self.cash + sum(p["qty"] * prices[t] for t, p in self.positions.items())

    def accrue_interest(self, days=1):
        self.cash *= (1 + CASH_RATE) ** (days / 365)

    def rebalance(self, target, opens, i, date, slots):
        """Sell what is not in target, buy what is new, at today's open."""
        slip = COSTS["slippage"]
        for t in list(self.positions):
            if t in target:
                continue
            p = self.positions.pop(t)
            px = opens[t] * (1 - slip)
            value = p["qty"] * px
            cost = trade_cost(t, "sell", value)
            self.cash += value - cost
            self.costs_paid += cost
            pnl = value - cost - p["cost_basis"]
            self.trades.append(dict(date=str(date.date()), side="SELL", ticker=t,
                                    qty=p["qty"], price=round(px, 2), pnl=round(pnl, 2)))
        new = [t for t in sorted(target) if t not in self.positions]
        if not new:
            return
        equity = self.equity(opens)
        for t in new:
            px = opens[t] * (1 + slip)
            if not px or math.isnan(px):
                continue
            budget = min(equity / slots, self.cash)
            qty = int(budget / (px * (1 + COSTS["stamp_buy"] + COSTS["stt_stock"])))
            if qty < 1:
                continue
            value = qty * px
            cost = trade_cost(t, "buy", value)
            if value + cost > self.cash:
                qty -= 1
                if qty < 1:
                    continue
                value = qty * px
                cost = trade_cost(t, "buy", value)
            self.cash -= value + cost
            self.costs_paid += cost
            self.positions[t] = dict(qty=qty, entry_i=i, entry_px=px, cost_basis=value + cost)
            self.trades.append(dict(date=str(date.date()), side="BUY", ticker=t,
                                    qty=qty, price=round(px, 2), pnl=0.0))
