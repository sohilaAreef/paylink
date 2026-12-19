from datetime import date
from decimal import Decimal

from app import main
from app.fees.calculator import FeeCalculator
from app.fees.config import FEE_CONFIG


def test_fee_for_uses_configured_rules():
    assert main.fee_for("electroco", Decimal(350)) == Decimal("2.50")
    assert main.fee_for("topupnet", Decimal(100)) == Decimal("1.50")
    assert main.fee_for("topupnet", Decimal(10)) == Decimal("1.00")


def test_promotion_applies_through_fee_for(monkeypatch):
    config = {
        **FEE_CONFIG,
        "promotion": {
            "biller": "topupnet",
            "start": "2026-12-01",
            "end": "2026-12-31",
        },
    }
    calculator = FeeCalculator(config, today=lambda: date(2026, 12, 18))
    monkeypatch.setattr(main, "calculator", calculator)
    assert main.fee_for("topupnet", Decimal(100)) == Decimal("0.00")
    assert main.fee_for("electroco", Decimal(100)) == Decimal("2.50")
