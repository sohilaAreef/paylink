"""Biller integrations.

Every adapter module inside this package is imported automatically, so adding
a new biller only needs a new folder with its adapter and a config entry.
"""

import importlib
import pkgutil

from .factory import create_adapter, register

__all__ = ["create_adapter", "register"]

for _module in pkgutil.walk_packages(__path__, prefix=f"{__name__}."):
    importlib.import_module(_module.name)
