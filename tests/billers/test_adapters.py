from decimal import Decimal as D

import httpx
import pytest

from app.billers.aquaco.adapter import AquaCoAdapter
from app.billers.base import BillerStatus
from app.billers.electroco.adapter import ElectroCoAdapter
from app.billers.factory import create_adapter, register
from app.billers.topupnet.adapter import TopUpNetAdapter


def mock_client(handler):
    return httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler))


def timeout_handler(request):
    raise httpx.ReadTimeout("biller too slow")


def xml_response(body: str) -> httpx.Response:
    return httpx.Response(200, text=body, headers={"content-type": "application/xml"})


# ---------------- ElectroCo ----------------


@pytest.fixture
def electroco():
    return ElectroCoAdapter(base_url="http://test")


def test_electroco_inquiry_converts_piasters_to_egp(electroco, monkeypatch):
    def handler(request):
        return httpx.Response(
            200, json={"meter_number": "12345", "amount_piasters": 35000}
        )

    monkeypatch.setattr(electroco, "_client", mock_client(handler))
    inquiry = electroco.inquire("12345")
    assert inquiry.amount == D("350.00")


def test_electroco_payment_paid(electroco, monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"status": "paid", "biller_reference": "EC-1"})

    monkeypatch.setattr(electroco, "_client", mock_client(handler))
    result = electroco.pay("P1", "12345", D("350.00"))
    assert result.status == BillerStatus.PAID
    assert result.biller_ref == "EC-1"


def test_electroco_payment_refused(electroco, monkeypatch):
    def handler(request):
        return httpx.Response(503, json={"detail": "temporarily unavailable"})

    monkeypatch.setattr(electroco, "_client", mock_client(handler))
    result = electroco.pay("P1", "12345", D("350.00"))
    assert result.status == BillerStatus.REFUSED
    assert result.reason == "temporarily unavailable"


def test_electroco_timeout_becomes_unknown(electroco, monkeypatch):
    monkeypatch.setattr(electroco, "_client", mock_client(timeout_handler))
    result = electroco.pay("P1", "12345", D("350.00"))
    assert result.status == BillerStatus.UNKNOWN


# ---------------- AquaCo ----------------


@pytest.fixture
def aquaco():
    return AquaCoAdapter(base_url="http://test")


def test_aquaco_inquiry_reads_amount(aquaco, monkeypatch):
    def handler(request):
        return xml_response(
            "<AquaInquiryResponse><AmountDue>120.00</AmountDue></AquaInquiryResponse>"
        )

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    assert aquaco.inquire("98765").amount == D("120.00")


def test_aquaco_inquiry_without_amount_raises(aquaco, monkeypatch):
    def handler(request):
        return xml_response("<AquaInquiryResponse/>")

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    with pytest.raises(ValueError):
        aquaco.inquire("98765")


def test_aquaco_payment_paid(aquaco, monkeypatch):
    def handler(request):
        return xml_response(
            "<AquaPaymentResponse><Reference>AQ-1</Reference>"
            "<Status>paid</Status></AquaPaymentResponse>"
        )

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    result = aquaco.pay("P1", "98765", D("100.00"))
    assert result.status == BillerStatus.PAID
    assert result.biller_ref == "AQ-1"


def test_aquaco_refusal_gives_clear_reason(aquaco, monkeypatch):
    """Hard case 3: AquaCo refuses, so the payment fails with a clear reason."""

    def handler(request):
        return xml_response(
            "<AquaPaymentResponse><Code>WATER-REFUSED</Code>"
            "<Reason>Payment exceeds the bill amount</Reason></AquaPaymentResponse>"
        )

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    result = aquaco.pay("P1", "98765", D("500.00"))
    assert result.status == BillerStatus.REFUSED
    assert "المبلغ" in result.reason


def test_aquaco_unknown_error_code_uses_biller_reason(aquaco, monkeypatch):
    def handler(request):
        return xml_response(
            "<AquaPaymentResponse><Code>X1</Code>"
            "<Reason>Account closed</Reason></AquaPaymentResponse>"
        )

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    result = aquaco.pay("P1", "98765", D("10.00"))
    assert result.reason == "Account closed"


def test_aquaco_error_without_details_uses_default_reason(aquaco, monkeypatch):
    def handler(request):
        return xml_response("<AquaPaymentResponse/>")

    monkeypatch.setattr(aquaco, "_client", mock_client(handler))
    result = aquaco.pay("P1", "98765", D("10.00"))
    assert result.status == BillerStatus.REFUSED
    assert result.reason


def test_aquaco_timeout_becomes_unknown(aquaco, monkeypatch):
    monkeypatch.setattr(aquaco, "_client", mock_client(timeout_handler))
    result = aquaco.pay("P1", "98765", D("10.00"))
    assert result.status == BillerStatus.UNKNOWN


# ---------------- TopUpNet ----------------


@pytest.fixture
def topupnet():
    return TopUpNetAdapter(base_url="http://test", callback_url="http://app/cb")


def test_topupnet_accepted_is_pending_and_sends_callback_url(topupnet, monkeypatch):
    seen = {}

    def handler(request):
        seen["body"] = request.read().decode()
        return httpx.Response(
            200, json={"status": "accepted", "biller_reference": "TUN-1"}
        )

    monkeypatch.setattr(topupnet, "_client", mock_client(handler))
    result = topupnet.pay("P1", "01012345678", D("50.00"))
    assert result.status == BillerStatus.PENDING
    assert result.biller_ref == "TUN-1"
    assert "http://app/cb" in seen["body"]


def test_topupnet_refused(topupnet, monkeypatch):
    def handler(request):
        return httpx.Response(400, json={"status": "refused"})

    monkeypatch.setattr(topupnet, "_client", mock_client(handler))
    result = topupnet.pay("P1", "01012345678", D("50.00"))
    assert result.status == BillerStatus.REFUSED


def test_topupnet_timeout_becomes_unknown(topupnet, monkeypatch):
    monkeypatch.setattr(topupnet, "_client", mock_client(timeout_handler))
    result = topupnet.pay("P1", "01012345678", D("50.00"))
    assert result.status == BillerStatus.UNKNOWN


def test_topupnet_has_no_inquiry(topupnet):
    with pytest.raises(NotImplementedError):
        topupnet.inquire("01012345678")


# ---------------- Factory ----------------


def test_factory_builds_registered_adapters_from_config():
    settings = {
        "billers": {
            "electroco": {"base_url": "http://e"},
            "aquaco": {"base_url": "http://a"},
            "topupnet": {"base_url": "http://t", "callback_url": "http://cb"},
        }
    }
    assert isinstance(create_adapter("electroco", settings), ElectroCoAdapter)
    assert isinstance(create_adapter("aquaco", settings), AquaCoAdapter)
    assert isinstance(create_adapter("topupnet", settings), TopUpNetAdapter)


def test_new_biller_needs_only_registration_and_config():
    """Hard case 8: a new biller is one new class plus config, nothing else."""

    @register("fakeco")
    class FakeCoAdapter:
        code = "fakeco"

        def __init__(self, base_url: str):
            self.base_url = base_url

    adapter = create_adapter("fakeco", {"billers": {"fakeco": {"base_url": "http://f"}}})
    assert isinstance(adapter, FakeCoAdapter)


# ---------------- Factory ----------------


def test_factory_builds_registered_adapters_from_config():
    settings = {
        "billers": {
            "electroco": {"base_url": "http://e"},
            "aquaco": {"base_url": "http://a"},
            "topupnet": {"base_url": "http://t", "callback_url": "http://cb"},
        }
    }
    assert isinstance(create_adapter("electroco", settings), ElectroCoAdapter)
    assert isinstance(create_adapter("aquaco", settings), AquaCoAdapter)
    assert isinstance(create_adapter("topupnet", settings), TopUpNetAdapter)


def test_new_biller_needs_only_registration_and_config():
    """Hard case 8: a new biller is one new class plus config, nothing else."""

    @register("fakeco")
    class FakeCoAdapter:
        code = "fakeco"

        def __init__(self, base_url: str):
            self.base_url = base_url

    adapter = create_adapter("fakeco", {"billers": {"fakeco": {"base_url": "http://f"}}})
    assert isinstance(adapter, FakeCoAdapter)
