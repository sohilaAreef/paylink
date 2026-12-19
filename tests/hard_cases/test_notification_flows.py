from decimal import Decimal as D

import httpx

from app.billers.aquaco.adapter import AquaCoAdapter
from app.billers.base import BillerStatus
from app.notifications.service import RetryingNotificationService
from app.shared.events import PaymentCompleted, PaymentFailed


class InMemoryBus:
    """Minimal bus for tests; the real one is wired by the payment owner."""

    def __init__(self):
        self._handlers = {}

    def subscribe(self, event_type, handler):
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event):
        for handler in self._handlers.get(type(event), []):
            handler(event)


def test_case3_aquaco_refusal_becomes_failed_event_and_sms_with_reason(monkeypatch):
    refusal = (
        "<AquaPaymentResponse><Code>WATER-REFUSED</Code>"
        "<Reason>Payment exceeds the bill amount</Reason></AquaPaymentResponse>"
    )

    def handler(request):
        return httpx.Response(
            200, text=refusal, headers={"content-type": "application/xml"}
        )

    adapter = AquaCoAdapter(base_url="http://test")
    monkeypatch.setattr(
        adapter,
        "_client",
        httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler)),
    )
    sms_outbox = []
    service = RetryingNotificationService(
        {
            "sms": lambda user, message: sms_outbox.append((user, message)),
            "push": lambda user, message: None,
        }
    )
    bus = InMemoryBus()
    service.subscribe_to(bus)

    result = adapter.pay("P1", "98765", D("500.00"))
    assert result.status == BillerStatus.REFUSED

    bus.publish(PaymentFailed("P1", "w1", result.reason))

    assert len(sms_outbox) == 1
    assert sms_outbox[0][0] == "w1"
    assert "المبلغ" in sms_outbox[0][1]


def test_case5_sms_provider_down_sms_retried_then_undelivered():
    def sms_down(user_id, message):
        raise ConnectionError("SMS provider down")

    pushed = []
    service = RetryingNotificationService(
        {"sms": sms_down, "push": lambda user, message: pushed.append(message)}
    )
    bus = InMemoryBus()
    service.subscribe_to(bus)

    # Publishing must not raise: the payment flow continues.
    bus.publish(PaymentCompleted("P1", "w1", D("350.00"), D("2.50")))

    sms = next(n for n in service.store if n.channel == "sms")
    assert sms.attempts == 3
    assert sms.status == "UNDELIVERED"
    assert len(pushed) == 1
