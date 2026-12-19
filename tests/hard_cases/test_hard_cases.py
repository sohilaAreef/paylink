from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def new_wallet(balance: str = "1000.00") -> str:
    response = client.post("/api/wallets", json={"owner_id": "test", "available": balance})
    return response.json()["id"]


def wallet_amounts(wallet_id: str) -> tuple[Decimal, Decimal]:
    body = client.get(f"/api/wallets/{wallet_id}").json()
    return Decimal(str(body["available"])), Decimal(str(body["held"]))


def create_payment(wallet_id: str, biller_id: str, amount: str, reference: str) -> dict:
    response = client.post(
        "/api/payments",
        json={
            "wallet_id": wallet_id,
            "biller_id": biller_id,
            "amount": amount,
            "reference": reference,
        },
    )
    return response.json()


def test_case6_duplicate_topupnet_callback_is_ignored_and_logged():
    wallet_id = new_wallet("1000.00")
    reference = uuid4().hex
    payment = create_payment(wallet_id, "topupnet", "100.00", reference)
    assert payment["status"] == "FundsHeld"

    callback = {"payment_reference": reference, "outcome": "success"}
    first = client.post("/api/callbacks/topupnet", json=callback).json()
    second = client.post("/api/callbacks/topupnet", json=callback).json()

    assert first["ignored"] is False
    assert first["status"] == "Completed"
    assert second["ignored"] is True
    assert second["status"] == "Completed"

    # Charged exactly once: 100.00 + 1.50 fee
    assert wallet_amounts(wallet_id) == (Decimal("898.50"), Decimal("0.00"))
    ledger = client.get(f"/api/wallets/{wallet_id}/ledger").json()
    assert [entry["movement"] for entry in ledger].count("capture") == 1

    # The ignored duplicate must be logged
    audit = client.get("/api/audit").json()
    assert any(
        entry["action"] == "duplicate_callback_ignored"
        and entry["target"] == payment["payment_id"]
        for entry in audit
    )
