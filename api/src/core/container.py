"""Dependency Injection Container."""

from typing import Any, Callable, TypeVar, Type, Optional

T = TypeVar("T")


class Container:
    """
    Simple dependency injection container.
    Supports singleton registration and lazy instantiation.
    """

    def __init__(self):
        self._services: dict[type, Any] = {}
        self._factories: dict[type, Callable[..., Any]] = {}

    def register_singleton(self, interface: Type[T], implementation: T) -> None:
        """Register a singleton instance."""
        self._services[interface] = implementation

    def register_factory(self, interface: Type[T], factory: Callable[..., T]) -> None:
        """Register a factory function for lazy instantiation."""
        self._factories[interface] = factory

    def get(self, interface: Type[T]) -> T:
        """Get an instance of the registered interface."""
        # First check singleton instances
        if interface in self._services:
            return self._services[interface]

        # Then check factories
        if interface in self._factories:
            instance = self._factories[interface]()
            # Cache as singleton after first creation
            self._services[interface] = instance
            return instance

        raise KeyError(f"No registration found for {interface}")

    def has(self, interface: Type[T]) -> bool:
        """Check if an interface is registered."""
        return interface in self._services or interface in self._factories


# Global container instance
_container: Optional[Container] = None


def get_container() -> Container:
    """Get the global container instance."""
    global _container
    if _container is None:
        _container = Container()
    return _container
