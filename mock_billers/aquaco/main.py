from xml.etree.ElementTree import Element, SubElement, tostring

from fastapi import FastAPI, Request
from fastapi.responses import Response

app = FastAPI(title="AquaCo SOAP-style Mock")
payments: dict[str, dict] = {}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "biller": "aquaco"}


@app.post("/soap/inquiry")
async def inquiry(request: Request) -> Response:
    await request.body()
    xml = tostring(Element("AquaInquiryResponse"), encoding="unicode")
    return Response(content=xml, media_type="application/xml")


@app.post("/soap/payment")
async def payment(request: Request) -> Response:
    body = await request.body()
    text = body.decode("utf-8", errors="ignore")
    reference = "AQ-UNKNOWN"
    for token in text.split():
        if "reference" in token.lower():
            reference = token.replace("reference=", "").strip("<>/")
    if "failure" in text.lower():
        root = Element("AquaPaymentResponse")
        SubElement(root, "Code").text = "WATER-REFUSED"
        SubElement(root, "Reason").text = "Payment exceeds the bill amount"
        status = "failed"
    else:
        root = Element("AquaPaymentResponse")
        SubElement(root, "Reference").text = reference
        SubElement(root, "Status").text = "paid"
        status = "paid"
    payments[reference] = {"reference": reference, "status": status}
    return Response(content=tostring(root, encoding="unicode"), media_type="application/xml")
