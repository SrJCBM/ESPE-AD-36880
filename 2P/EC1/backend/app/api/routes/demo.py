from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from fastapi import APIRouter, Depends
from opentelemetry import context
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.exceptions import InsufficientStockException, PaymentFailedException
from app.core.telemetry import RECENT_LOGS, get_current_trace_id, get_metrics_summary, tracer
from app.db.database import SessionLocal
from app.db.models import DEMO_EVENT_CATEGORY, TicketOrder, User
from app.domain.interfaces import PaymentGateway
from app.domain.strategies import (
    FailingPaymentGateway,
    SimulatedPaymentGateway,
    get_pricing_strategy,
)
from app.repositories.sqlalchemy_repos import (
    SqlAlchemyEventRepository,
    SqlAlchemyOrderRepository,
)
from app.services.purchase_service import PurchaseService

router = APIRouter(prefix="/api/v1/demo", tags=["Demo Técnica (ACID / Observabilidad)"])


def create_lab_event() -> int:
    # Cada ejecución tiene su propia fila de inventario. El catálogo omite esta categoría.
    with SessionLocal() as db:
        return SqlAlchemyEventRepository(db).create_event(
            title="Última entrada · Laboratorio ACID",
            venue="ESPE",
            event_date=date.today().isoformat(),
            category=DEMO_EVENT_CATEGORY,
            base_price=20,
            total_stock=1,
        ).id


def read_committed_state(event_id: int) -> dict:
    # Una sesión nueva lee los cambios confirmados en PostgreSQL, fuera de la compra.
    with SessionLocal() as db:
        event = SqlAlchemyEventRepository(db).get_by_id(event_id)
        return {
            "stock": event.available_stock,
            "confirmed_order_ids": SqlAlchemyOrderRepository(db).confirmed_ids_for_event(event_id),
        }


def run_purchase(
    db: Session,
    user_id: int,
    username: str,
    event_id: int,
    quantity: int,
    gateway: PaymentGateway,
    scenario: str,
) -> TicketOrder:
    service = PurchaseService(
        db=db,
        event_writer=SqlAlchemyEventRepository(db),
        order_repo=SqlAlchemyOrderRepository(db),
    )
    return service.purchase_tickets(
        user_id=user_id,
        username=username,
        event_id=event_id,
        quantity=quantity,
        pricing_strategy=get_pricing_strategy("standard"),
        payment_gateway=gateway,
        scenario=scenario,
    )


@router.post("/atomicity")
def demonstrate_atomicity(current_user: User = Depends(get_current_user)):
    event_id = create_lab_event()
    before = read_committed_state(event_id)
    try:
        with SessionLocal() as db:
            run_purchase(
                db, current_user.id, current_user.username, event_id, 1,
                FailingPaymentGateway(), "atomic_rollback",
            )
    except PaymentFailedException as exc:
        exc.details.update(event_id=event_id, before=before, after=read_committed_state(event_id))
        raise
    raise RuntimeError("La pasarela de prueba debía rechazar el pago")


@router.post("/consistency")
def demonstrate_consistency(current_user: User = Depends(get_current_user)):
    event_id = create_lab_event()
    before = read_committed_state(event_id)
    try:
        with SessionLocal() as db:
            run_purchase(
                db, current_user.id, current_user.username, event_id, 2,
                SimulatedPaymentGateway(), "consistency_demo",
            )
    except InsufficientStockException as exc:
        exc.details.update(before=before, after=read_committed_state(event_id))
        raise
    raise RuntimeError("La compra debía rechazarse por stock insuficiente")


@router.post("/concurrency")
def simulate_concurrency(current_user: User = Depends(get_current_user)):
    event_id = create_lab_event()
    before = read_committed_state(event_id)
    user_id, username = current_user.id, current_user.username
    start = Barrier(2, timeout=5)

    with tracer.start_as_current_span("demo.concurrency_simulation") as span:
        span.set_attribute("event.id", event_id)
        parent_context = context.get_current()

        def run_worker(worker: int) -> dict:
            # Cada hilo usa su propia sesión, pero participa en la misma traza.
            token = context.attach(parent_context)
            try:
                with SessionLocal() as db:
                    start.wait()
                    order = run_purchase(
                        db, user_id, username, event_id, 1,
                        SimulatedPaymentGateway(), f"concurrency_worker_{worker}",
                    )
                    return {"worker": worker, "status": "SUCCESS", "order_id": order.id}
            except InsufficientStockException as exc:
                return {"worker": worker, "status": "REJECTED", "error_code": exc.error_code}
            finally:
                context.detach(token)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(run_worker, (1, 2)))

        return {
            "event_id": event_id,
            "trace_id": get_current_trace_id(),
            "before": before,
            "after": read_committed_state(event_id),
            "results": results,
        }


@router.get("/logs")
def get_recent_logs(current_user: User = Depends(get_current_user)):
    return {"logs": list(RECENT_LOGS)}


@router.get("/metrics")
def get_live_metrics(current_user: User = Depends(get_current_user)):
    return get_metrics_summary()
