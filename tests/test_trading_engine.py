import os
import tempfile
import unittest
from decimal import Decimal
from trading_engine import AutonomousTradingEngine, PaperBroker, TradingLimits, create_engine_from_environment


class TradingEngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, "state.json")
        self.audit = os.path.join(self.tmp.name, "audit.jsonl")
        limits = TradingLimits(Decimal("100"), Decimal("0.10"), Decimal("0.02"), 2)
        self.engine = AutonomousTradingEngine(limits, self.state, self.audit)

    def proposal(self, qty="0.001", price="1000"):
        return {"symbol": "BTC-USD", "side": "buy", "quantity": qty, "reference_price": price}

    def test_paper_fill_and_persistence(self):
        result = self.engine.evaluate_and_execute([self.proposal()])[0]
        self.assertEqual(result["status"], "paper_filled")
        self.assertEqual(result["mode"], "paper")
        restored = PaperBroker(Decimal("100"), self.state)
        self.assertEqual(restored.positions["BTC-USD"]["quantity"], Decimal("0.001"))

    def test_position_limit(self):
        result = self.engine.evaluate_and_execute([self.proposal("0.02")])[0]
        self.assertEqual(result["status"], "rejected")
        self.assertIn("position-size", result["reason"])

    def test_order_limit(self):
        self.engine.broker.orders_today = 2
        result = self.engine.evaluate_and_execute([self.proposal()])[0]
        self.assertEqual(result["status"], "rejected")

    def test_cannot_sell_unheld_asset(self):
        result = self.engine.evaluate_and_execute([{
            "symbol": "ETH", "side": "sell", "quantity": "1", "reference_price": "100"
        }])[0]
        self.assertEqual(result["status"], "rejected")

    def test_nonfinite_values_invalid(self):
        result = self.engine.evaluate_and_execute([self.proposal("NaN")])[0]
        self.assertEqual(result["status"], "invalid")

    def test_audit_log_written(self):
        self.engine.evaluate_and_execute([self.proposal()])
        with open(self.audit, encoding="utf-8") as f:
            self.assertIn('"mode": "paper"', f.read())

    def test_live_trading_locked(self):
        old = os.environ.get("AMRIELLE_LIVE_TRADING_ENABLED")
        os.environ["AMRIELLE_LIVE_TRADING_ENABLED"] = "true"
        try:
            with self.assertRaises(RuntimeError):
                create_engine_from_environment()
        finally:
            if old is None:
                os.environ.pop("AMRIELLE_LIVE_TRADING_ENABLED", None)
            else:
                os.environ["AMRIELLE_LIVE_TRADING_ENABLED"] = old


if __name__ == "__main__":
    unittest.main()
