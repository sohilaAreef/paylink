from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app import main
from app.billers.base import BillerResult, BillerStatus

client = TestClient(main.app)


class FakeAdapter:
    def __init__(self, status):
        self.status = status

    def pay(self, payment_ref, account_ref, amount):
        return BillerResult(self.status, reason="test reason")


def new_wallet(amount="1000", verification="basic"):
    body = {"owner_id": "t", "available": amount, "verification": verification}
    return client.post("/api/wallets", json=body).json()["id"]


def balances(wallet_id):
    body = client.get(f"/api/wallets/{wallet_id}").json()
    return Decimal(str(body["available"])), Decimal(str(body["held"]))


def pay(wallet_id, amount="100", biller="electroco", key=None, **extra):
    body = {"wallet_id": wallet_id, "biller_id": biller, "amount": amount, "reference": "meter-1"}
    headers = {"Idempotency-Key": key} if key else {}
    return client.post("/api/payments", json={**body, **extra}, headers=headers)


@pytest.mark.parametrize(
    ("status", "expected", "available", "held"),
    [
        (BillerStatus.PAID, "Completed", "897.50", "0"),
        (BillerStatus.REFUSED, "Failed", "1000", "0"),
        (BillerStatus.UNKNOWN, "Unknown", "897.50", "102.50"),
        (BillerStatus.PENDING, "SentToBiller", "897.50", "102.50"),
    ],
)
def test_biller_result_drives_payment(monkeypatch, status, expected, available, held):
    monkeypatch.setitem(main.adapters, "electroco", FakeAdapter(status))
    wallet = new_wallet()
    assert pay(wallet).json()["status"] == expected
    assert balances(wallet) == (Decimal(available), Decimal(held))


def test_refund_after_failure_does_not_credit_twice():
    wallet = new_wallet()
    payment = pay(wallet).json()["payment_id"]
    client.post(f"/api/payments/{payment}/fail")
    for _ in range(2):
        assert client.post(f"/api/payments/{payment}/refund").status_code == 200
    assert balances(wallet) == (Decimal(1000), Decimal(0))


@pytest.mark.parametrize("path", ["hold", "capture", "release", "refund"])
def test_no_public_money_movement(path):
    body = {"amount": "5", "reason": "x", "payment_id": "x"}
    assert client.post(f"/api/wallets/{new_wallet()}/{path}", json=body).status_code == 404


def test_negative_opening_balance_is_rejected():
    body = {"owner_id": "t", "available": "-1"}
    assert client.post("/api/wallets", json=body).status_code == 422


def test_idempotency_key_is_per_wallet_and_per_request():
    first, second = new_wallet(), new_wallet()
    one = pay(first, key="K").json()
    two = pay(second, key="K").json()
    assert one["payment_id"] != two["payment_id"]
    assert pay(first, amount="200", key="K").status_code == 409


@pytest.mark.parametrize("amount", ["1", "10001"])
def test_single_payment_limit(amount):
    assert pay(new_wallet("50000"), amount=amount).json()["status"] == "Rejected"


def test_daily_limit_adds_up():
    wallet = new_wallet("50000")
    assert pay(wallet, amount="3000").json()["status"] == "FundsHeld"
    assert pay(wallet, amount="3000").json()["message"] == "Daily payment limit exceeded"


def test_sixth_payment_in_a_minute_blocks_temporarily():
    wallet = new_wallet()
    codes = [pay(wallet, amount="10").status_code for _ in range(6)]
    assert codes == [200] * 5 + [403]
    main.velocity_blocks[wallet] = main.now()
    assert pay(wallet, amount="10").status_code == 200


def test_agent_gets_commission_once():
    customer, agent = new_wallet(), new_wallet("0")
    payment = pay(customer, agent_id=agent).json()["payment_id"]
    client.post(f"/api/payments/{payment}/complete")
    client.post(f"/api/payments/{payment}/complete")
    assert balances(agent) == (Decimal(1), Decimal(0))


def test_same_meter_twice_can_be_reconciled():
    wallet = new_wallet()
    pay(wallet)
    pay(wallet)
    body = {"biller_id": "electroco", "settlement_csv": "reference,status,amount\n"}
    assert client.post("/api/reconciliation", json=body).status_code == 200
    body["settlement_csv"] = "bad"
    assert client.post("/api/reconciliation", json=body).status_code == 400
