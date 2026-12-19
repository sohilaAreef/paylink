from decimal import Decimal

import httpx

from ..base import BillerResult, BillerStatus, Inquiry
from ..factory import register


def piasters_to_egp(piasters: int) -> Decimal:
    return (Decimal(piasters) / 100).quantize(Decimal("0.01"))


@register("electroco")
class ElectroCoAdapter:
    code = "electroco"

    def __init__(self, base_url: str, timeout: float = 10.0):
        self._client = httpx.Client(base_url=base_url, timeout=timeout)

    def inquire(self, account_ref: str) -> Inquiry:
        response = self._client.post(
            "/bills/inquire", json={"meter_number": account_ref}
        )
        response.raise_for_status()
        amount = piasters_to_egp(response.json()["amount_piasters"])
        return Inquiry(account_ref, amount)

    def pay(self, payment_ref: str, account_ref: str, amount: Decimal) -> BillerResult:
        try:
            response = self._client.post(
                "/payments",
                json={
                    "reference": payment_ref,
                    "meter_number": account_ref,
                    "amount": str(amount),
                },
            )
        except httpx.TransportError:
            return BillerResult(BillerStatus.UNKNOWN, reason="no response")
        body = response.json()
        if response.status_code == 200 and body.get("status") == "paid":
            return BillerResult(BillerStatus.PAID, body.get("biller_reference"))
        return BillerResult(
            BillerStatus.REFUSED, reason=body.get("detail", "refused by ElectroCo")
        )
