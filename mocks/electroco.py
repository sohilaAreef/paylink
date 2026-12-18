from fastapi import FastAPI
import asyncio

app = FastAPI()
MODE = {"delay": 0.0, "fail": False}
BILLS = {"12345": "350.00"}
SEEN = {}   # idempotency by reference

@app.post("/_mode")                      # test hook
def set_mode(m: dict):
    MODE.update(m); return MODE

@app.get("/bills/{meter}")
def bill(meter: str):
    return {"meter_number": meter, "amount_due": BILLS.get(meter, "0.00")}

@app.post("/payments")
async def pay(p: dict):
    await asyncio.sleep(MODE["delay"])
    if MODE["fail"]:
        return {"status": "refused", "message": "service unavailable"}
    return SEEN.setdefault(p["reference"],
        {"status": "paid", "transaction_id": f"EC-{p['reference']}"})
