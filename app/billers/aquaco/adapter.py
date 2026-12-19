import xml.etree.ElementTree as ET
from decimal import Decimal

import httpx

from ..base import BillerResult, BillerStatus, Inquiry
from ..factory import register

XML_HEADERS = {"Content-Type": "application/xml"}
ERROR_MESSAGES = {"WATER-REFUSED": "المبلغ أكبر من قيمة الفاتورة"}
DEFAULT_ERROR = "تم رفض الدفع من شركة المياه"


@register("aquaco")
class AquaCoAdapter:
    code = "aquaco"

    def __init__(self, base_url: str, timeout: float = 10.0):
        self._client = httpx.Client(base_url=base_url, timeout=timeout)

    @staticmethod
    def _xml(tag: str, fields: dict[str, str]) -> str:
        root = ET.Element(tag)
        for name, value in fields.items():
            ET.SubElement(root, name).text = value
        return ET.tostring(root, encoding="unicode")

    def inquire(self, account_ref: str) -> Inquiry:
        response = self._client.post(
            "/soap/inquiry",
            content=self._xml("InquiryRequest", {"AccountNumber": account_ref}),
            headers=XML_HEADERS,
        )
        response.raise_for_status()
        amount = ET.fromstring(response.text).findtext("AmountDue")
        if amount is None:
            raise ValueError("AquaCo inquiry returned no amount")
        return Inquiry(account_ref, Decimal(amount))

    def pay(self, payment_ref: str, account_ref: str, amount: Decimal) -> BillerResult:
        body = self._xml(
            "PaymentRequest",
            {
                "Reference": payment_ref,
                "AccountNumber": account_ref,
                "Amount": str(amount),
            },
        )
        try:
            response = self._client.post(
                "/soap/payment", content=body, headers=XML_HEADERS
            )
        except httpx.TransportError:
            return BillerResult(BillerStatus.UNKNOWN, reason="no response")
        root = ET.fromstring(response.text)
        if root.findtext("Status") == "paid":
            return BillerResult(BillerStatus.PAID, root.findtext("Reference"))
        code = root.findtext("Code", default="")
        reason = ERROR_MESSAGES.get(code) or root.findtext("Reason") or DEFAULT_ERROR
        return BillerResult(BillerStatus.REFUSED, reason=reason)
