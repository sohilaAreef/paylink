from abc import ABC, abstractmethod


class ReconciliationService(ABC):
    """Owner: C. Compare settlement file with payments, report differences."""

    @abstractmethod
    def reconcile(self, biller_id: str, settlement_file: str) -> list[dict]: ...
