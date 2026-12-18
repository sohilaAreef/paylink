def test_interfaces_import():
    import app.catalog.service
    import app.fees.strategy
    import app.fraud.chain
    import app.integration.adapter
    import app.notifications.service
    import app.payment.service
    import app.reconciliation.service
    import app.wallet.service  # noqa: F401
    from app.shared.events import PaymentCompleted, PaymentFailed  # noqa: F401
    from app.shared.types import PaymentStatus

    assert len(PaymentStatus) == 8
