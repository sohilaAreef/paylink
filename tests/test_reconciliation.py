import pytest

from app.reconciliation.service import ReconciliationService


def test_settlement_payment_marked_failed_is_reported():
    service = ReconciliationService()
    payments = [
        {"reference": "pay-1", "status": "Failed", "amount": "35.00"},
        {"reference": "pay-2", "status": "Completed", "amount": "20.00"},
    ]
    settlement = "reference,status,amount\npay-1,paid,35.00\npay-2,paid,20.00\n"

    report = service.reconcile("electroco", settlement, payments)

    assert report == [
        {
            "biller_id": "electroco",
            "reference": "pay-1",
            "type": "status_mismatch",
            "local_status": "Failed",
            "settlement_status": "paid",
            "local_amount": "35.00",
            "settlement_amount": "35.00",
        }
    ]


def test_settlement_flags_amount_mismatch_and_missing_completed_payment():
    service = ReconciliationService()
    payments = [
        {"reference": "pay-1", "status": "Completed", "amount": "35.00"},
        {"reference": "pay-2", "status": "Completed", "amount": "20.00"},
    ]

    report = service.reconcile(
        "aquaco",
        "reference,status,amount\npay-1,paid,35.01\n",
        payments,
    )

    assert [entry["type"] for entry in report] == [
        "amount_mismatch",
        "missing_from_settlement",
    ]


def test_settlement_requires_expected_columns():
    with pytest.raises(ValueError, match="reference, status, and amount"):
        ReconciliationService().reconcile("electroco", "reference,status\n", [])


def test_duplicate_settlement_reference_is_rejected():
    settlement = "reference,status,amount\npay-1,paid,1.00\npay-1,paid,1.00\n"

    with pytest.raises(ValueError, match="Duplicate settlement reference: pay-1"):
        ReconciliationService().reconcile("electroco", settlement, [])


def test_settlement_row_with_missing_values_is_rejected():
    with pytest.raises(ValueError, match="row 2 has a missing required value"):
        ReconciliationService().reconcile("electroco", "reference,status,amount\npay-1,,1.00\n", [])
