"""Fault injection (Teja).

Add a new fault type by writing a ``FaultInjector`` subclass in this package,
decorating it with ``@default_registry.register`` and importing its module
below so that it is registered when the CLI starts.
"""

# Import injector modules so every FaultType is registered when the CLI starts.
from app.faults import (  # noqa: F401
    api_timeout,
    bad_deployment,
    config_error,
    db_cache_failure,
    network_delay,
    service_crash,
)
from app.faults.base import FaultInjector, FaultWindow
from app.faults.changes import (
    ChangeEvent,
    ChangeLogger,
    inject_decoy_change,
    pick_decoy_service,
    should_inject_decoy,
    write_label_json,
)
from app.faults.registry import FaultRegistry, default_registry

__all__ = [
    "ChangeEvent",
    "ChangeLogger",
    "FaultInjector",
    "FaultRegistry",
    "FaultWindow",
    "default_registry",
    "inject_decoy_change",
    "pick_decoy_service",
    "should_inject_decoy",
    "write_label_json",
]
