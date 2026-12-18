from datetime import date
from decimal import Decimal as D

import pytest

from app.fees.calculator import FeeCalculator

CONFIG = {
    "fees": {
        "electroco": {"type": "fixed", "value": "2.50"},
        "aquaco": {"type": "fixed", "value": "2.50"},
        "topupnet": {"type": "percentage", "rate": "0.015", "minimum": "1.00"},
        "netco": {"type": "tiered", "threshold": "200", "low": "2.00", "high": "4.00"},
    },
    "promotion": {"biller": "topupnet", "start": "2026-12-01", "end": "2026-12-31"},
    "commission_rate": "0.40",
}


def calc(today=date(2026, 11, 1)):
    return FeeCalculator(CONFIG, today=lambda: today)


@pytest.mark.parametrize("biller", ["electroco", "aquaco"])
def test_fixed_fee(biller):
    assert calc().fee(biller, D("350.00")) == D("2.50")


def test_topup_percentage():
    assert calc().fee("topupnet", D(200)) == D("3.00")
<<<<<<< HEAD


def test_topup_minimum_one_egp():
    assert calc().fee("topupnet", D(10)) == D("1.00")  # 0.15 -> min 1


def test_internet_tier_boundary():
    assert calc().fee("netco", D(200)) == D("2.00")  # up to 200 inclusive
=======

def test_topup_minimum_one_egp():
    assert calc().fee("topupnet", D(10)) == D("1.00")   # 0.15 -> min 1

def test_internet_tier_boundary():
    assert calc().fee("netco", D(200)) == D("2.00")     # up to 200 inclusive
>>>>>>> origin/main
    assert calc().fee("netco", D("200.01")) == D("4.00")


def test_promotion_zero_fee_inside_period():
    assert calc(date(2026, 12, 18)).fee("topupnet", D(100)) == D("0.00")
<<<<<<< HEAD


def test_promotion_only_for_chosen_biller():
    assert calc(date(2026, 12, 18)).fee("electroco", D(100)) == D("2.50")

=======

def test_promotion_only_for_chosen_biller():
    assert calc(date(2026, 12, 18)).fee("electroco", D(100)) == D("2.50")
>>>>>>> origin/main

def test_promotion_boundaries_inclusive():
    assert calc(date(2026, 12, 1)).fee("topupnet", D(100)) == D("0.00")
    assert calc(date(2026, 12, 31)).fee("topupnet", D(100)) == D("0.00")
    assert calc(date(2027, 1, 1)).fee("topupnet", D(100)) == D("1.50")
<<<<<<< HEAD


def test_commission_is_40_percent_of_fee():
    assert calc().commission("electroco", D(350)) == D("1.00")


def test_commission_zero_when_promotion():
    assert calc(date(2026, 12, 18)).commission("topupnet", D(100)) == D("0.00")

=======

def test_commission_is_40_percent_of_fee():
    assert calc().commission("electroco", D(350)) == D("1.00")

def test_commission_zero_when_promotion():
    assert calc(date(2026, 12, 18)).commission("topupnet", D(100)) == D("0.00")
>>>>>>> origin/main

def test_no_float_in_results():
    assert isinstance(calc().fee("topupnet", D(100)), D)
