def test_interfaces_import():
    import app.wallet.service  # noqa: F401
    import app.integration.adapter  # noqa: F401
    import app.fees.strategy  # noqa: F401
    import app.fraud.chain  # noqa: F401
    import app.payment.service  # noqa: F401
    import app.catalog.service  # noqa: F401
    import app.notifications.service  # noqa: F401
    import app.reconciliation.service  # noqa: F401
    from app.shared.events import PaymentCompleted, PaymentFailed  # noqa: F401
    from app.shared.types import PaymentStatus
    assert len(PaymentStatus) == 8
