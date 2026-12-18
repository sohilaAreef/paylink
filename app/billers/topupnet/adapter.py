from decimal import Decimal

import httpx

from ..base import BillerResult, BillerStatus, Inquiry
from ..factory import register


@register("topupnet")
class TopUpNetAdapter:
    code = "topupnet"

    def __init__(self, base_url: str, callback_url: str, timeout: float = 10.0):
        self._client = httpx.Client(base_url=base_url, timeout=timeout)
        self._callback_url = callback_url

    def inquire(self, account_ref: str) -> Inquiry:
        raise NotImplementedError("TopUpNet has no inquiry; the customer picks the amount")

    def pay(self, payment_ref: str, account_ref: str, amount: Decimal) -> BillerResult:
        try:
            response = self._client.post(
                "/topups",
                json={
                    "reference": payment_ref,
                    "phone_number": account_ref,
                    "amount": str(amount),
                    "callback_url": self._callback_url,
                },
            )
        except httpx.TimeoutException:
            return BillerResult(BillerStatus.UNKNOWN, reason="timeout")
        body = response.json()
        if response.status_code == 200 and body.get("status") == "accepted":
            return BillerResult(BillerStatus.PENDING, body.get("transaction_id"))
        return BillerResult(BillerStatus.REFUSED, reason=body.get("message", "refused"))
