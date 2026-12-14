import time

from app.core.exceptions import (
    InsufficientStockException,
    ResourceNotFoundException,
    ValidationBusinessException,
)
from app.core.telemetry import (
    get_current_trace_id,
    logger,
    purchase_duration_hist,
    purchase_errors_counter,
    purchases_counter,
    record_purchase_metric,
    tracer,
)
from app.db.models import TicketOrder
from app.domain.interfaces import (
    EventStockWriterProtocol,
    OrderRepositoryProtocol,
    PaymentGateway,
    PricingStrategy,
    PurchaseTransaction,
)


# ==============================================================================
# PRINCIPIO SOLID: D - Dependency Inversion Principle (DIP)
# La API inyecta la sesión y los repositorios tras contratos pequeños.
# La compra usa esos mismos contratos con dobles en las pruebas unitarias.
# ==============================================================================
class PurchaseService:
    def __init__(
        self,
        db: PurchaseTransaction,
        event_writer: EventStockWriterProtocol,
        order_repo: OrderRepositoryProtocol,
    ):
        self._db = db
        self._event_writer = event_writer
        self._order_repo = order_repo

    def purchase_tickets(
        self,
        user_id: int,
        username: str,
        event_id: int,
        quantity: int,
        pricing_strategy: PricingStrategy,
        payment_gateway: PaymentGateway,
        scenario: str = "normal",
    ) -> TicketOrder:
        start_time = time.perf_counter()

        if quantity <= 0:
            raise ValidationBusinessException("La cantidad de entradas debe ser mayor a 0")

        with tracer.start_as_current_span("purchase.execute") as span:
            span.set_attribute("event.id", event_id)
            span.set_attribute("ticket.tier", pricing_strategy.tier_name)
            span.set_attribute("ticket.quantity", quantity)
            span.set_attribute("demo.scenario", scenario)

            try:
                # Aislamiento: validar el stock después de bloquear la fila.
                # Consistencia: reservar solo si hay stock suficiente.
                with tracer.start_as_current_span("purchase.lock_and_validate_stock"):
                    event = self._event_writer.get_by_id_for_update(event_id)
                    if not event:
                        raise ResourceNotFoundException(
                            f"El evento id={event_id} no existe"
                        )

                    if event.available_stock < quantity:
                        raise InsufficientStockException(
                            message=(
                                f"Stock insuficiente para '{event.title}'. "
                                f"Disponible: {event.available_stock}, solicitado: {quantity}"
                            ),
                            details={
                                "event_id": event_id,
                                "available_stock": event.available_stock,
                                "requested": quantity,
                            },
                        )

                with tracer.start_as_current_span("purchase.decrement_stock"):
                    self._event_writer.decrement_stock(event, quantity)

                with tracer.start_as_current_span("purchase.calculate_and_charge"):
                    unit_price = pricing_strategy.calculate_unit_price(event.base_price)
                    total_amount = round(unit_price * quantity, 2)
                    payment_ref = payment_gateway.charge(
                        amount=total_amount, user_id=user_id, event_id=event_id
                    )

                with tracer.start_as_current_span("purchase.create_order"):
                    trace_id = get_current_trace_id()
                    order = self._order_repo.create_order(
                        user_id=user_id,
                        event_id=event_id,
                        tier=pricing_strategy.tier_name,
                        quantity=quantity,
                        unit_price=unit_price,
                        total_amount=total_amount,
                        payment_reference=payment_ref,
                        trace_id=trace_id,
                    )

                # Atomicidad: descuento y orden se confirman en la misma transacción.
                self._db.commit()
            except Exception as exc:
                self._db.rollback()
                elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
                attrs = {"tier": pricing_strategy.tier_name, "scenario": scenario, "status": "error"}
                purchases_counter.add(1, attrs)
                purchase_errors_counter.add(1, attrs)
                purchase_duration_hist.record(elapsed_ms, attrs)
                record_purchase_metric(elapsed_ms, success=False)

                logger.warning(
                    f"Transacción revertida (ROLLBACK) en evento {event_id}: {exc}",
                    extra={
                        "event.name": "ticket_purchase_rolled_back",
                        "event.id": event_id,
                        "user.username": username,
                        "ticket.tier": pricing_strategy.tier_name,
                        "ticket.quantity": quantity,
                        "demo.scenario": scenario,
                    },
                )
                raise

            self._db.refresh(order)

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            attrs = {"tier": pricing_strategy.tier_name, "scenario": scenario, "status": "ok"}
            purchases_counter.add(1, attrs)
            purchase_duration_hist.record(elapsed_ms, attrs)
            record_purchase_metric(elapsed_ms, success=True)

            logger.info(
                f"Compra confirmada #{order.id}: {quantity}x {pricing_strategy.tier_name} "
                f"para '{event.title}' (${total_amount:.2f})",
                extra={
                    "event.name": "ticket_purchase_confirmed",
                    "event.id": event_id,
                    "order.id": order.id,
                    "user.username": username,
                    "ticket.tier": pricing_strategy.tier_name,
                    "ticket.quantity": quantity,
                    "demo.scenario": scenario,
                },
            )
            return order

    def list_user_orders(self, user_id: int) -> list[TicketOrder]:
        with tracer.start_as_current_span("orders.list_user"):
            return self._order_repo.list_by_user(user_id)
