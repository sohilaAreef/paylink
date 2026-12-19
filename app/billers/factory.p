from collections.abc import Callable
from typing import Any

_REGISTRY: dict[str, type] = {}


def register(code: str) -> Callable[[type], type]:
    """Class decorator that registers a biller adapter under its code."""

    def decorator(cls: type) -> type:
        _REGISTRY[code] = cls
        return cls

    return decorator


def create_adapter(code: str, settings: dict[str, Any]) -> Any:
    """Build the adapter for `code` using its entry in settings["billers"]."""
    return _REGISTRY[code](**settings["billers"][code])
    
