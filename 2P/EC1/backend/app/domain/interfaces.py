from abc import ABC, abstractmethod
from typing import Protocol
from app.db.models import Event, TicketOrder, User


# ==============================================================================
# PRINCIPIO SOLID: I - Interface Segregation Principle (ISP)
# Se segregan las interfaces por capacidad específica en lugar de crear un
# repositorio monolítico. Consultar el catálogo, crear un evento y reservar
# stock son contratos distintos. La compra solo recibe el contrato de stock.
# ==============================================================================
class UserRepositoryProtocol(Protocol):
    def get_by_username(self, username: str) -> User | None: ...
    def get_by_id(self, user_id: int) -> User | None: ...
    def create(self, username: str, email: str, full_name: str, hashed_password: str) -> User: ...


class EventReaderProtocol(Protocol):
    def list_all(self) -> list[Event]: ...
    def get_by_id(self, event_id: int) -> Event | None: ...


class EventStockWriterProtocol(Protocol):
    def get_by_id_for_update(self, event_id: int) -> Event | None: ...
    def decrement_stock(self, event: Event, quantity: int) -> Event: ...


class EventCreatorProtocol(Protocol):
    def create_event(
        self,
        title: str,
        venue: str,
        event_date: str,
        category: str,
        base_price: float,
        total_stock: int,
    ) -> Event: ...


class PurchaseTransaction(Protocol):
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def refresh(self, order: TicketOrder) -> None: ...


class OrderRepositoryProtocol(Protocol):
    def create_order(
        self,
        user_id: int,
        event_id: int,
        tier: str,
        quantity: int,
        unit_price: float,
        total_amount: float,
        payment_reference: str,
        trace_id: str | None,
    ) -> TicketOrder: ...

    def list_by_user(self, user_id: int) -> list[TicketOrder]: ...
    def list_all(self) -> list[TicketOrder]: ...


# ==============================================================================
# PRINCIPIO SOLID: D - Dependency Inversion Principle (DIP)
# Los servicios de alto nivel (PurchaseService) dependen de estas abstracciones
# (PricingStrategy y PaymentGateway), no de implementaciones concretas.
# ==============================================================================
class PricingStrategy(ABC):
    """Abstracción para calcular el precio unitario según el tipo de entrada."""

    @property
    @abstractmethod
    def tier_name(self) -> str:
        pass

    @abstractmethod
    def calculate_unit_price(self, base_price: float) -> float:
        pass


class PaymentGateway(ABC):
    """Abstracción para procesar el cobro de una orden."""

    @abstractmethod
    def charge(self, amount: float, user_id: int, event_id: int) -> str:
        """Procesa el cobro y retorna una referencia, o lanza PaymentFailedException."""
        pass
