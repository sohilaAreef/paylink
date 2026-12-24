import json
import time
from urllib.request import Request, urlopen
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI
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


def send_callback(url: str, reference: str) -> None:
    time.sleep(2)
    body = json.dumps({"payment_reference": reference, "outcome": "success"}).encode()
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=5):
        pass


@app.post("/payments")
def pay(payload: Payment, background: BackgroundTasks) -> dict:
    if payload.callback_url:
        background.add_task(send_callback, payload.callback_url, payload.reference)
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
