from decimal import Decimal

import pytest

from app.notifications.service import (
    NotificationService,
    RetryingNotificationService,
)
from app.shared.events import PaymentCompleted, PaymentFailed



class FlakySender:
    """Fails the first `failures` calls, then succeeds."""

    def __init__(self, failures: int = 0):
        self.failures = failures
        self.calls = 0

    def __call__(self, user_id: str, message: str) -> None:
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("provider down")


def make_service(sms=None, push=None):
    return RetryingNotificationService(
        {"sms": sms or FlakySender(), "push": push or FlakySender()}
    )


def test_implements_the_module_contract():
    assert isinstance(make_service(), NotificationService)


def test_sent_on_first_attempt():
    service = make_service()
    assert service.send("u1", "sms", "hello") is True
    assert service.store[0].status == "SENT"
    assert service.store[0].attempts == 1


def test_retries_then_succeeds():
    service = make_service(sms=FlakySender(failures=2))
    assert service.send("u1", "sms", "hello") is True
    assert service.store[0].status == "SENT"
    assert service.store[0].attempts == 3


def test_marked_undelivered_after_three_attempts():
    sms = FlakySender(failures=99)
    service = make_service(sms=sms)
    assert service.send("u1", "sms", "hello") is False
    assert service.store[0].status == "UNDELIVERED"
    assert service.store[0].attempts == 3
    assert sms.calls == 3


def test_unknown_channel_is_rejected():
    with pytest.raises(ValueError):
        make_service().send("u1", "fax", "hello")


def completed(wallet_id="w1"):
    return PaymentCompleted("P1", wallet_id, Decimal("350.00"), Decimal("2.50"))


def test_completed_event_sends_sms_and_push():
    service = make_service()
    service.on_completed(completed())
    assert {n.channel for n in service.store} == {"sms", "push"}
    assert all(n.status == "SENT" for n in service.store)
    assert all(n.user_id == "w1" for n in service.store)


def test_failed_event_message_contains_reason():
    service = make_service()
    service.on_failed(PaymentFailed("P1", "w1", "المبلغ أكبر من قيمة الفاتورة"))
    assert all("المبلغ أكبر" in n.message for n in service.store)


def test_sms_provider_down_payment_flow_not_broken():
    """Hard case 5: SMS down, nothing raises and push is still sent."""
    service = make_service(sms=FlakySender(failures=99))
    service.on_completed(completed())
    by_channel = {n.channel: n for n in service.store}
    assert by_channel["sms"].status == "UNDELIVERED"
    assert by_channel["sms"].attempts == 3
    assert by_channel["push"].status == "SENT"


def test_subscribes_to_payment_events():
    class FakeBus:
        def __init__(self):
            self.subscriptions = []

        def publish(self, event):
            pass

        def subscribe(self, event_type, handler):
            self.subscriptions.append(event_type)

    bus = FakeBus()
    make_service().subscribe_to(bus)
    assert set(bus.subscriptions) == {PaymentCompleted, PaymentFailed}
    
