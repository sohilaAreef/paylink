from abc import ABC, abstractmethod

from app.shared.types import Biller


class BillerCatalog(ABC):
    """Owner: B. Billers, required fields, min/max, active/disabled."""

    @abstractmethod
    def list_billers(self) -> list[Biller]: ...

    @abstractmethod
    def get(self, biller_id: str) -> Biller: ...
