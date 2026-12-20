import pytest
from decimal import Decimal
from app.wallet.service import InMemoryWalletService
from concurrent.futures import ThreadPoolExecutor

def test_empty_wallet_has_zero_balance():
    wallet = InMemoryWalletService()

    available, held = wallet.get_balance("wallet-1")

    assert available == Decimal("0.00")
    assert held == Decimal("0.00")


def test_top_up_increases_available_balance():
    wallet = InMemoryWalletService()

    wallet.top_up("wallet-1", Decimal("100.00"))

    available, held = wallet.get_balance("wallet-1")
    assert available == Decimal("100.00")
    assert held == Decimal("0.00")


def test_credit_increases_available_balance():
    wallet = InMemoryWalletService()

    wallet.credit("wallet-1", Decimal("50.00"), "refund")

    available, held = wallet.get_balance("wallet-1")
    assert available == Decimal("50.00")
    assert held == Decimal("0.00")


def test_hold_moves_amount_from_available_to_held():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))

    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")

    available, held = wallet.get_balance("wallet-1")
    assert available == Decimal("70.00")
    assert held == Decimal("30.00")


def test_capture_removes_amount_from_held_balance():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))
    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")

    wallet.capture("payment-1")

    available, held = wallet.get_balance("wallet-1")
    assert available == Decimal("70.00")
    assert held == Decimal("0.00")


def test_release_returns_amount_to_available_balance():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))
    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")

    wallet.release("payment-1")

    available, held = wallet.get_balance("wallet-1")
    assert available == Decimal("100.00")
    assert held == Decimal("0.00")

def test_hold_rejects_insufficient_balance():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("50.00"))

    with pytest.raises(ValueError, match="Insufficient available balance"):
        wallet.hold("wallet-1", Decimal("100.00"), "payment-1")


def test_hold_rejects_duplicate_payment():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))
    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")

    with pytest.raises(ValueError, match="Payment already has a hold"):
        wallet.hold("wallet-1", Decimal("30.00"), "payment-1")


def test_top_up_rejects_zero_amount():
    wallet = InMemoryWalletService()

    with pytest.raises(ValueError, match="Amount must be greater than zero"):
        wallet.top_up("wallet-1", Decimal("0.00"))


def test_top_up_rejects_float_amount():
    wallet = InMemoryWalletService()

    with pytest.raises(TypeError, match="Amount must be a Decimal"):
        wallet.top_up("wallet-1", 100.0)


def test_capture_rejects_already_captured_payment():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))
    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")
    wallet.capture("payment-1")

    with pytest.raises(ValueError, match="No active hold found"):
        wallet.capture("payment-1")


def test_release_rejects_already_released_payment():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))
    wallet.hold("wallet-1", Decimal("30.00"), "payment-1")
    wallet.release("payment-1")

    with pytest.raises(ValueError, match="No active hold found"):
        wallet.release("payment-1")



def test_concurrent_holds_do_not_exceed_available_balance():
    wallet = InMemoryWalletService()
    wallet.top_up("wallet-1", Decimal("100.00"))

    def try_hold(payment_id):
        try:
            wallet.hold("wallet-1", Decimal("80.00"), payment_id)
            return "success"
        except ValueError:
            return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            try_hold,
            ["payment-1", "payment-2"]
        ))

    assert results.count("success") == 1
    assert results.count("rejected") == 1

    available, held = wallet.get_balance("wallet-1")

    assert available == Decimal("20.00")
    assert held == Decimal("80.00")