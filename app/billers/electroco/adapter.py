from decimal import Decimal

import httpx

from ..base import BillerResult, BillerStatus, Inquiry
from ..factory import register


@register("electroco")
class ElectroCoAdapter:
    code = "electroco"

    def __init__(self, base_url: str, timeout: float = 10.0):
        self._c = httpx.Client(base_url=base_url, timeout=timeout)

    def inquire(self, account_ref):
        r = self._c.get(f"/bills/{account_ref}")
        r.raise_for_status()
        return Inquiry(account_ref, Decimal(str(r.json()["amount_due"])))

    def pay(self, payment_ref, account_ref, amount):
        try:
            r = self._c.post("/payments", json={
                "reference": payment_ref,          # unique reference
                "meter_number": account_ref,
                "amount": str(amount),
            })
        except httpx.TimeoutException:
            return BillerResult(BillerStatus.UNKNOWN, reason="timeout")
        body = r.json()
        if r.status_code == 200 and body.get("status") == "paid":
            return BillerResult(BillerStatus.PAID, body.get("transaction_id"))
        return BillerResult(BillerStatus.REFUSED, reason=body.get("message", "refused"))
