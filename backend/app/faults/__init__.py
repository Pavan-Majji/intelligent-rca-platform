"""Fault injection (Teja).

Add a new fault type by writing a ``FaultInjector`` subclass in this package,
decorating it with ``@default_registry.register`` and importing its module
below so that it is registered when the CLI starts.
"""

from app.faults.base import FaultInjector, FaultWindow
from app.faults.registry import FaultRegistry, default_registry

# Import injector modules here, for example:
# from app.faults import service_crash  # noqa: F401

__all__ = ["FaultInjector", "FaultRegistry", "FaultWindow", "default_registry"]
