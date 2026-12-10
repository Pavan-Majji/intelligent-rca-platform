"""Maps a fault type to the class that implements it."""

from app.domain.enums import FaultType
from app.faults.base import FaultInjector

InjectorClass = type[FaultInjector]


class FaultRegistry:
    """Lookup table of available fault injectors."""

    def __init__(self) -> None:
        self._injectors: dict[FaultType, InjectorClass] = {}

    def register(self, injector_cls: InjectorClass) -> InjectorClass:
        """Class decorator: ``@default_registry.register``."""
        fault_type = injector_cls.fault_type
        if fault_type in self._injectors:
            raise ValueError(f"Fault type '{fault_type}' is already registered.")
        self._injectors[fault_type] = injector_cls
        return injector_cls

    def get(self, fault_type: FaultType) -> FaultInjector | None:
        """Return a new injector instance, or None when not implemented yet."""
        injector_cls = self._injectors.get(fault_type)
        return injector_cls() if injector_cls else None

    def available(self) -> list[FaultType]:
        return sorted(self._injectors)


default_registry = FaultRegistry()
