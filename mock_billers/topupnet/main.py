from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="TopUpNet Mock")
callbacks: dict[str, list[str]] = {}


class Payment(BaseModel):
    reference: str
    phone_number: str
    amount: float
    callback_url: str | None = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "biller": "topupnet"}


@app.post("/payments")
def pay(payload: Payment) -> dict:
    callbacks.setdefault(payload.reference, [])
    return {
        "reference": payload.reference,
        "biller_reference": f"TUN-{uuid4()}",
        "status": "accepted",
        "callback_url": payload.callback_url,
    }


@app.post("/callbacks/{reference}")
def callback(reference: str, outcome: str = "success") -> dict:
    callbacks.setdefault(reference, [])
    callbacks[reference].append(outcome)
    return {
        "reference": reference,
        "status": outcome,
        "accepted_once": len([item for item in callbacks[reference] if item == outcome]) == 1,
        "callback_count": len(callbacks[reference]),
    }
