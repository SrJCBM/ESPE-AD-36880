from types import SimpleNamespace
import pytest

from app.core.exceptions import InsufficientStockException, PaymentFailedException
from app.domain.interfaces import PricingStrategy
from app.domain.strategies import (
    FailingPaymentGateway,
    SimulatedPaymentGateway,
    StudentPricingStrategy,
    VipPricingStrategy,
    get_pricing_strategy,
)
from app.services.purchase_service import PurchaseService


class FakeSession:
    """Simula Session de SQLAlchemy para verificar commit vs rollback en pruebas unitarias."""

    def __init__(self):
        self.committed = False
        self.rolled_back = False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def refresh(self, obj):
        pass


class FakeEventStockWriter:
    def __init__(self, event):
        self.event = event

    def get_by_id_for_update(self, event_id: int):
        return self.event if self.event and self.event.id == event_id else None

    def decrement_stock(self, event, quantity: int):
        event.available_stock -= quantity
        return event

class FakeOrderRepo:
    def __init__(self):
        self.orders = []

    def create_order(self, **kwargs):
        order = SimpleNamespace(id=len(self.orders) + 1, **kwargs)
        self.orders.append(order)
        return order

    def list_by_user(self, user_id: int):
        return self.orders

    def list_all(self):
        return self.orders


def test_ocp_and_lsp_pricing_strategies():
    """Verifica OCP y LSP: distintas estrategias sustituyen a PricingStrategy sin romper el contrato."""
    assert get_pricing_strategy("standard").calculate_unit_price(100.0) == 100.0
    assert VipPricingStrategy().calculate_unit_price(100.0) == 150.0
    assert StudentPricingStrategy().calculate_unit_price(100.0) == 75.0

    # Extensión sin modificar PurchaseService (OCP)
    class EarlyBirdPricingStrategy(PricingStrategy):
        @property
        def tier_name(self) -> str:
            return "early_bird"

        def calculate_unit_price(self, base_price: float) -> float:
            return round(base_price * 0.80, 2)

    assert EarlyBirdPricingStrategy().calculate_unit_price(100.0) == 80.0


def test_dip_purchase_success_commits_transaction():
    """Verifica DIP y camino feliz: descuenta stock, crea orden y hace commit."""
    db = FakeSession()
    event = SimpleNamespace(id=1, title="Concierto", base_price=40.0, available_stock=5)
    service = PurchaseService(
        db=db,
        event_writer=FakeEventStockWriter(event),
        order_repo=FakeOrderRepo(),
    )

    order = service.purchase_tickets(
        user_id=1,
        username="admin",
        event_id=1,
        quantity=2,
        pricing_strategy=VipPricingStrategy(),
        payment_gateway=SimulatedPaymentGateway(),
    )

    assert order.total_amount == 120.0  # 40 * 1.5 * 2
    assert event.available_stock == 3
    assert db.committed is True
    assert db.rolled_back is False


def test_acid_atomicity_rollback_on_payment_failure():
    """Verifica Atomicidad y LSP: si FailingPaymentGateway falla, se ejecuta rollback."""
    db = FakeSession()
    event = SimpleNamespace(id=1, title="Concierto", base_price=40.0, available_stock=5)
    order_repo = FakeOrderRepo()
    service = PurchaseService(
        db=db,
        event_writer=FakeEventStockWriter(event),
        order_repo=order_repo,
    )

    with pytest.raises(PaymentFailedException):
        service.purchase_tickets(
            user_id=1,
            username="admin",
            event_id=1,
            quantity=2,
            pricing_strategy=get_pricing_strategy("standard"),
            payment_gateway=FailingPaymentGateway(),
        )

    assert db.rolled_back is True
    assert db.committed is False
    assert len(order_repo.orders) == 0


def test_consistency_insufficient_stock_raises_and_rolls_back():
    """Verifica Consistencia: no permite comprar más entradas que el stock disponible."""
    db = FakeSession()
    event = SimpleNamespace(id=1, title="Final", base_price=50.0, available_stock=1)
    service = PurchaseService(
        db=db,
        event_writer=FakeEventStockWriter(event),
        order_repo=FakeOrderRepo(),
    )

    with pytest.raises(InsufficientStockException):
        service.purchase_tickets(
            user_id=1,
            username="admin",
            event_id=1,
            quantity=3,
            pricing_strategy=get_pricing_strategy("standard"),
            payment_gateway=SimulatedPaymentGateway(),
        )

    assert db.rolled_back is True
    assert event.available_stock == 1
