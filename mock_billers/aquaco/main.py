from decimal import Decimal
from xml.etree.ElementTree import Element, SubElement, fromstring, tostring

from fastapi import FastAPI, Request
from fastapi.responses import Response

app = FastAPI(title="AquaCo SOAP-style Mock")
payments: dict[str, dict] = {}
BILL_AMOUNT = Decimal("120.00")


def xml_response(root: Element) -> Response:
    return Response(
        content=tostring(root, encoding="unicode"), media_type="application/xml"
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "biller": "aquaco"}


@app.post("/soap/inquiry")
async def inquiry(request: Request) -> Response:
    await request.body()
    root = Element("AquaInquiryResponse")
    SubElement(root, "AmountDue").text = str(BILL_AMOUNT)
    return xml_response(root)


@app.post("/soap/payment")
async def payment(request: Request) -> Response:
    request_xml = fromstring((await request.body()).decode("utf-8"))
    reference = request_xml.findtext("Reference", default="AQ-UNKNOWN")
    amount = Decimal(request_xml.findtext("Amount", default="0"))
    root = Element("AquaPaymentResponse")
    if amount > BILL_AMOUNT:
        SubElement(root, "Code").text = "WATER-REFUSED"
        SubElement(root, "Reason").text = "Payment exceeds the bill amount"
        status = "failed"
    else:
        SubElement(root, "Reference").text = reference
        SubElement(root, "Status").text = "paid"
        status = "paid"
    payments[reference] = {"reference": reference, "status": status}
    return xml_response(root)
