import hashlib
import hmac
import json
from decimal import Decimal

import httpx

from ..base import BillerResult, BillerStatus, Inquiry
from ..factory import register


def piasters_to_egp(piasters: int) -> Decimal:
    return (Decimal(piasters) / 100).quantize(Decimal("0.01"))


def egp_to_piasters(amount: Decimal) -> int:
    return int((amount * 100).to_integral_value())


@register("electroco")
class ElectroCoAdapter:
    """ElectroCo API v2: amounts in piasters, every request signed (HMAC-SHA256)."""

    code = "electroco"

    def __init__(self, base_url: str, api_secret: str, timeout: float = 10.0):
        self._client = httpx.Client(base_url=base_url, timeout=timeout)
        self._secret = api_secret.encode()

    def _post(self, path: str, body: dict) -> httpx.Response:
        raw = json.dumps(body, separators=(",", ":"), sort_keys=True)
        signature = hmac.new(self._secret, raw.encode(), hashlib.sha256).hexdigest()
        return self._client.post(
            path,
            content=raw,
            headers={"Content-Type": "application/json", "X-Signature": signature},
        )

    def inquire(self, account_ref: str) -> Inquiry:
        response = self._post("/bills/inquire", {"meter_number": account_ref})
        response.raise_for_status()
        return Inquiry(account_ref, piasters_to_egp(response.json()["amount_piasters"]))

    def pay(self, payment_ref: str, account_ref: str, amount: Decimal) -> BillerResult:
        try:
            response = self._post(
                "/payments",
                {
                    "reference": payment_ref,
                    "meter_number": account_ref,
                    "amount_piasters": egp_to_piasters(amount),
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
