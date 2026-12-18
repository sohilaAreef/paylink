import csv
from collections.abc import Iterable, Mapping
from decimal import Decimal
from io import StringIO


class ReconciliationService:
    """Compare a biller's CSV settlement against PayLink's payment records."""

    def reconcile(
        self,
        biller_id: str,
        settlement_file: str,
        payments: Iterable[Mapping[str, str]],
    ) -> list[dict[str, str | None]]:
        expected: dict[str, Mapping[str, str]] = {}
        for payment in payments:
            reference = payment["reference"]
            if reference in expected:
                raise ValueError(f"Duplicate payment reference: {reference}")
            expected[reference] = payment

        reader = csv.DictReader(StringIO(settlement_file))
        required_fields = {"reference", "status", "amount"}
        if reader.fieldnames is None or not required_fields.issubset(reader.fieldnames):
            raise ValueError("Settlement CSV must contain reference, status, and amount columns")

        discrepancies: list[dict[str, str | None]] = []
        seen_references: set[str] = set()
        for row_number, settlement in enumerate(reader, start=2):
            if any(
                not settlement.get(field) or not settlement[field].strip()
                for field in required_fields
            ):
                raise ValueError(f"Settlement CSV row {row_number} has a missing required value")
            settlement_record = {
                field: str(settlement[field]).strip() for field in required_fields
            }
            reference = settlement_record["reference"]
            if reference in seen_references:
                raise ValueError(f"Duplicate settlement reference: {reference}")
            seen_references.add(reference)

            payment = expected.get(reference)
            if payment is None:
                discrepancies.append(
                    self._discrepancy(
                        biller_id, reference, "unmatched_settlement", None, settlement_record
                    )
                )
                continue

            local_status = self._normalize_status(payment["status"])
            settlement_status = self._normalize_status(settlement_record["status"])
            if local_status != settlement_status:
                discrepancies.append(
                    self._discrepancy(
                        biller_id, reference, "status_mismatch", payment, settlement_record
                    )
                )
            elif Decimal(payment["amount"]) != Decimal(settlement_record["amount"]):
                discrepancies.append(
                    self._discrepancy(
                        biller_id, reference, "amount_mismatch", payment, settlement_record
                    )
                )

        for reference, payment in expected.items():
            if reference not in seen_references and self._normalize_status(payment["status"]) == "Completed":
                discrepancies.append(
                    self._discrepancy(biller_id, reference, "missing_from_settlement", payment, None)
                )

        return discrepancies

    @staticmethod
    def _normalize_status(status: str) -> str:
        normalized = status.strip().lower()
        if normalized in {"paid", "success", "completed"}:
            return "Completed"
        if normalized in {"failed", "refused"}:
            return "Failed"
        return status.strip()

    @staticmethod
    def _discrepancy(
        biller_id: str,
        reference: str,
        kind: str,
        payment: Mapping[str, str] | None,
        settlement: Mapping[str, str] | None,
    ) -> dict[str, str | None]:
        return {
            "biller_id": biller_id,
            "reference": reference,
            "type": kind,
            "local_status": payment["status"] if payment else None,
            "settlement_status": settlement["status"] if settlement else None,
            "local_amount": payment["amount"] if payment else None,
            "settlement_amount": settlement["amount"] if settlement else None,
        }
