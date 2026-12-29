"""Guarded, exchange-neutral paper-trading foundation for Amrielle.

No broker credentials, network client, or live-order implementation exists here.
Live trading is deliberately disabled pending a separately reviewed adapter.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path


ZERO = Decimal("0")


def dec(value, field="value"):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field} must be a valid decimal") from exc
    if not result.is_finite():
        raise ValueError(f"{field} must be finite")
    return result


@dataclass(frozen=True)
class TradingLimits:
    paper_capital: Decimal = Decimal("100.00")
    max_position_fraction: Decimal = Decimal("0.10")
    max_daily_loss_fraction: Decimal = Decimal("0.02")
    max_orders_per_day: int = 5

    @classmethod
    def from_env(cls):
        capital = dec(os.getenv("AMRIELLE_PAPER_CAPITAL", "100.00"), "paper capital")
        position = dec(os.getenv("AMRIELLE_MAX_POSITION_FRACTION", "0.10"), "position fraction")
        loss = dec(os.getenv("AMRIELLE_MAX_DAILY_LOSS_FRACTION", "0.02"), "daily loss fraction")
        orders = int(os.getenv("AMRIELLE_MAX_ORDERS_PER_DAY", "5"))
        if capital <= ZERO:
            raise ValueError("paper capital must be positive")
        if not ZERO < position <= Decimal("0.25"):
            raise ValueError("position fraction must be in (0, 0.25]")
        if not ZERO < loss <= Decimal("0.05"):
            raise ValueError("daily loss fraction must be in (0, 0.05]")
        if not 1 <= orders <= 20:
            raise ValueError("max orders per day must be 1..20")
        return cls(capital, position, loss, orders)


@dataclass(frozen=True)
class OrderIntent:
    symbol: str
    side: str
    quantity: Decimal
    reference_price: Decimal

    @classmethod
    def parse(cls, item):
        if not isinstance(item, dict):
            raise ValueError("order intent must be an object")
        symbol = str(item.get("symbol", "")).strip().upper()
        side = str(item.get("side", "")).strip().lower()
        quantity = dec(item.get("quantity"), "quantity")
        price = dec(item.get("reference_price"), "reference_price")
        if not symbol or len(symbol) > 20 or not symbol.replace("-", "").replace("/", "").isalnum():
            raise ValueError("invalid symbol")
        if side not in {"buy", "sell"}:
            raise ValueError("side must be buy or sell")
        if quantity <= ZERO or price <= ZERO:
            raise ValueError("quantity and reference price must be positive")
        return cls(symbol, side, quantity, price)


class PaperBroker:
    def __init__(self, capital, state_path=None):
        self.state_path = Path(state_path) if state_path else None
        self.cash = dec(capital, "capital")
        self.positions = {}
        self.realized_pnl_today = ZERO
        self.orders_today = 0
        self.session_date = datetime.now(timezone.utc).date().isoformat()
        if self.state_path and self.state_path.exists():
            self._load()

    def _load(self):
        data = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.cash = dec(data.get("cash", self.cash))
        self.positions = {
            symbol: {"quantity": dec(p["quantity"]), "average_price": dec(p["average_price"])}
            for symbol, p in data.get("positions", {}).items()
        }
        today = datetime.now(timezone.utc).date().isoformat()
        if data.get("session_date") == today:
            self.session_date = today
            self.realized_pnl_today = dec(data.get("realized_pnl_today", "0"))
            self.orders_today = int(data.get("orders_today", 0))

    def _save(self):
        if not self.state_path:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "mode": "paper", "session_date": self.session_date, "cash": str(self.cash),
            "positions": {s: {"quantity": str(p["quantity"]), "average_price": str(p["average_price"])}
                          for s, p in self.positions.items()},
            "realized_pnl_today": str(self.realized_pnl_today), "orders_today": self.orders_today,
        }
        temp = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temp.replace(self.state_path)

    def submit(self, order):
        notional = order.quantity * order.reference_price
        position = self.positions.get(order.symbol, {"quantity": ZERO, "average_price": ZERO})
        if order.side == "buy":
            if notional > self.cash:
                raise ValueError("insufficient paper cash")
            old_qty = position["quantity"]
            new_qty = old_qty + order.quantity
            avg = (old_qty * position["average_price"] + notional) / new_qty
            self.positions[order.symbol] = {"quantity": new_qty, "average_price": avg}
            self.cash -= notional
            realized = ZERO
        else:
            if order.quantity > position["quantity"]:
                raise ValueError("cannot sell more than held")
            realized = (order.reference_price - position["average_price"]) * order.quantity
            remaining = position["quantity"] - order.quantity
            if remaining == ZERO:
                self.positions.pop(order.symbol, None)
            else:
                self.positions[order.symbol] = {"quantity": remaining, "average_price": position["average_price"]}
            self.cash += notional
            self.realized_pnl_today += realized
        self.orders_today += 1
        self._save()
        return {
            "status": "paper_filled", "mode": "paper", "symbol": order.symbol, "side": order.side,
            "quantity": str(order.quantity), "simulated_price": str(order.reference_price),
            "simulated_notional": str(notional), "realized_pnl": str(realized), "cash_after": str(self.cash),
        }


class RiskManager:
    def __init__(self, limits):
        self.limits = limits

    def approve(self, order, broker):
        if broker.orders_today >= self.limits.max_orders_per_day:
            return False, "daily order limit reached"
        loss_floor = -(self.limits.paper_capital * self.limits.max_daily_loss_fraction)
        if broker.realized_pnl_today <= loss_floor:
            return False, "daily loss limit reached"
        if order.side == "buy":
            held = broker.positions.get(order.symbol, {"quantity": ZERO})["quantity"]
            total = held * order.reference_price + order.quantity * order.reference_price
            if total > self.limits.paper_capital * self.limits.max_position_fraction:
                return False, "position-size limit exceeded"
            if order.quantity * order.reference_price > broker.cash:
                return False, "insufficient available cash"
        elif order.quantity > broker.positions.get(order.symbol, {"quantity": ZERO})["quantity"]:
            return False, "sell quantity exceeds held position"
        return True, "approved by paper risk controls"


class AutonomousTradingEngine:
    def __init__(self, limits=None, state_path="trading_state.json", audit_path="trading_audit.jsonl"):
        self.limits = limits or TradingLimits.from_env()
        self.broker = PaperBroker(self.limits.paper_capital, state_path)
        self.risk = RiskManager(self.limits)
        self.audit_path = Path(audit_path) if audit_path else None

    def _audit(self, record):
        if self.audit_path:
            self.audit_path.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")

    def evaluate_and_execute(self, proposals):
        results = []
        for raw in proposals:
            try:
                order = OrderIntent.parse(raw)
                allowed, reason = self.risk.approve(order, self.broker)
                result = self.broker.submit(order) if allowed else {
                    "status": "rejected", "mode": "paper", "symbol": order.symbol, "side": order.side,
                    "reason": reason,
                }
                if allowed:
                    result["risk_decision"] = reason
            except (ValueError, TypeError) as exc:
                result = {"status": "invalid", "mode": "paper", "reason": str(exc)}
            record = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), **result}
            self._audit(record)
            results.append(record)
        return results


def create_engine_from_environment():
    if os.getenv("AMRIELLE_LIVE_TRADING_ENABLED", "false").strip().lower() == "true":
        raise RuntimeError("Live trading is not implemented; no live broker adapter is available.")
    return AutonomousTradingEngine(
        state_path=os.getenv("AMRIELLE_TRADING_STATE_PATH", "trading_state.json"),
        audit_path=os.getenv("AMRIELLE_TRADING_AUDIT_PATH", "trading_audit.jsonl"),
    )
