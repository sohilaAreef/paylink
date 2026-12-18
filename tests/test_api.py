from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app, payments

client = TestClient(app)


def new_wallet(amount="100.00"):
    response = client.post(
        "/api/wallets",
        json={"owner_id": "customer-1", "verification": "basic", "available": amount},
    )
    assert response.status_code == 200
    return response.json()


def test_wallet_ledger_and_topup():
    wallet = new_wallet("50")
    response = client.post(
        f"/api/wallets/{wallet['id']}/topup",
        json={"amount": "25", "source": "agent cash"},
    )
    assert response.status_code == 200
    assert Decimal(response.json()["available"]) == Decimal(75)
    assert len(client.get(f"/api/wallets/{wallet['id']}/ledger").json()) == 2


def test_idempotency_returns_same_payment_result():
    wallet = new_wallet("500")
    request = {
        "wallet_id": wallet["id"],
        "biller_id": "electroco",
        "amount": "350",
        "reference": "EC-IDEMPOTENT",
    }
    first = client.post("/api/payments", json=request, headers={"Idempotency-Key": "pay-1"})
    second = client.post("/api/payments", json=request, headers={"Idempotency-Key": "pay-1"})
    assert first.status_code == 200
    assert second.json() == first.json()


def test_two_concurrent_requests_never_exceed_available_balance():
    wallet = new_wallet("352.50")
    request = {
        "wallet_id": wallet["id"],
        "biller_id": "electroco",
        "amount": "350",
        "reference": "EC-CONCURRENT",
    }
    first = client.post("/api/payments", json=request)
    second = client.post(
        "/api/payments",
        json={**request, "reference": "EC-CONCURRENT-2"},
    )
    assert {first.json()["status"], second.json()["status"]} == {
        "FundsHeld",
        "Rejected",
    }
    current = client.get(f"/api/wallets/{wallet['id']}").json()
    assert Decimal(current["available"]) >= 0


def test_duplicate_topupnet_callback_is_ignored():
    wallet = new_wallet("500")
    payment = client.post(
        "/api/payments",
        json={
            "wallet_id": wallet["id"],
            "biller_id": "topupnet",
            "amount": "100",
            "reference": "TUN-DUPLICATE",
        },
    ).json()
    first = client.post(
        "/api/callbacks/topupnet",
        json={"payment_reference": "TUN-DUPLICATE", "outcome": "success"},
    )
    second = client.post(
        "/api/callbacks/topupnet",
        json={"payment_reference": "TUN-DUPLICATE", "outcome": "success"},
    )
    assert first.status_code == 200
    assert second.json()["ignored"] is True
    assert payments[payment["payment_id"]]["status"] == "Completed"


def test_failed_payment_releases_hold():
    wallet = new_wallet("500")
    payment = client.post(
        "/api/payments",
        json={
            "wallet_id": wallet["id"],
            "biller_id": "aquaco",
            "amount": "350",
            "reference": "AQ-REFUSE",
        },
    ).json()
    failed = client.post(f"/api/payments/{payment['payment_id']}/fail")
    assert failed.status_code == 200
    assert payments[payment["payment_id"]]["status"] == "Failed"
    wallet_after = client.get(f"/api/wallets/{wallet['id']}").json()
    assert Decimal(wallet_after["available"]) == Decimal(500)
    assert Decimal(wallet_after["held"]) == Decimal(0)


def test_reconciliation_flags_failed_payment_in_settlement():
    wallet = new_wallet("500")
    client.post(
        "/api/payments",
        json={
            "wallet_id": wallet["id"],
            "biller_id": "electroco",
            "amount": "350",
            "reference": "EC-SETTLE",
        },
    ).json()
    client.post(
        "/api/callbacks/topupnet",
        json={"payment_reference": "EC-SETTLE", "outcome": "failed"},
    )
    settlement = "reference,status,amount\nEC-SETTLE,paid,350.00\n"
    report = client.post(
        "/api/reconciliation",
        json={"biller_id": "electroco", "settlement_csv": settlement},
    )
    assert report.status_code == 200
    assert report.json()["discrepancies"]


def test_catalog_and_fraud_endpoints():
    billers = client.get("/api/billers")
    assert billers.status_code == 200
    assert len(billers.json()) >= 3
    wallet = new_wallet("100")
    fraud = client.post(
        "/api/fraud/check",
        params={"wallet_id": wallet["id"], "amount": "20"},
    )
    assert fraud.status_code == 200
    assert fraud.json()["allowed"] is True


def test_block_and_unblock_account():
    wallet = new_wallet("100")
    blocked = client.post(f"/api/accounts/{wallet['id']}/block")
    assert blocked.json()["blocked"] is True
    unblocked = client.post(f"/api/accounts/{wallet['id']}/unblock")
    assert unblocked.json()["blocked"] is False
