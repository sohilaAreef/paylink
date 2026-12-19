import os
import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="ElectroCo Mock", version="2")
payments: dict[str, dict] = {}


class Inquiry(BaseModel):
    meter_number: str


class Payment(BaseModel):
    reference: str
    meter_number: str
    amount: float


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "biller": "electroco", "api_version": "v2"}


@app.post("/bills/inquire")
def inquire(payload: Inquiry) -> dict:
    return {"meter_number": payload.meter_number, "amount_piasters": 35000, "currency": "EGP"}


@app.post("/payments")
def pay(payload: Payment) -> dict:
    time.sleep(float(os.getenv("ELECTROCO_DELAY", "0")))
    if os.getenv("ELECTROCO_FAIL", "0") == "1":
        raise HTTPException(503, "ElectroCo temporarily unavailable")
    if payload.reference in payments:
        return payments[payload.reference]
    result = {
        "reference": payload.reference,
        "biller_reference": f"EC-{uuid4()}",
        "status": "paid",
        "amount_piasters": round(payload.amount * 100),
    }
    payments[payload.reference] = result
    return result


@app.get("/payments/{reference}")
def query(reference: str) -> dict:
    if reference not in payments:
        raise HTTPException(404, "Payment not found")
    return payments[reference]
