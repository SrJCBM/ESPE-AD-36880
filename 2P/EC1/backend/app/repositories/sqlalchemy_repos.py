from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DEMO_EVENT_CATEGORY, Event, TicketOrder, User


# ==============================================================================
# PRINCIPIO SOLID: S - Single Responsibility Principle (SRP)
# Cada repositorio encapsula únicamente el acceso a datos de su entidad.
# ==============================================================================
class SqlAlchemyUserRepository:
    def __init__(self, db: Session):
        self._db = db

    def get_by_username(self, username: str) -> User | None:
        return self._db.query(User).filter(User.username == username).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self._db.query(User).filter(User.id == user_id).first()

    def create(self, username: str, email: str, full_name: str, hashed_password: str) -> User:
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
        )
        self._db.add(user)
        self._db.commit()
        self._db.refresh(user)
        return user


class SqlAlchemyEventRepository:
    def __init__(self, db: Session):
        self._db = db

    def list_all(self) -> list[Event]:
        return (
            self._db.query(Event)
            .filter(Event.category != DEMO_EVENT_CATEGORY)
            .order_by(Event.id.asc())
            .all()
        )

    def get_by_id(self, event_id: int) -> Event | None:
        return self._db.query(Event).filter(Event.id == event_id).first()

    def get_by_id_for_update(self, event_id: int) -> Event | None:
        """
        PROPIEDAD ACID: Aislamiento (Isolation)
        Utiliza SELECT ... FOR UPDATE para adquirir un bloqueo exclusivo de fila
        en PostgreSQL durante la transacción activa, evitando condiciones de carrera
        (sobreventa) cuando dos usuarios intentan comprar el último boleto a la vez.
        """
        stmt = select(Event).where(Event.id == event_id).with_for_update()
        return self._db.execute(stmt).scalar_one_or_none()

    def decrement_stock(self, event: Event, quantity: int) -> Event:
        event.available_stock -= quantity
        # El UPDATE llega a PostgreSQL antes del pago simulado y sigue sin confirmar.
        self._db.flush()
        return event

    def create_event(
        self,
        title: str,
        venue: str,
        event_date: str,
        category: str,
        base_price: float,
        total_stock: int,
    ) -> Event:
        event = Event(
            title=title,
            venue=venue,
            event_date=event_date,
            category=category,
            base_price=base_price,
            total_stock=total_stock,
            available_stock=total_stock,
        )
        self._db.add(event)
        self._db.commit()
        self._db.refresh(event)
        return event


class SqlAlchemyOrderRepository:
    def __init__(self, db: Session):
        self._db = db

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
    ) -> TicketOrder:
        order = TicketOrder(
            user_id=user_id,
            event_id=event_id,
            tier=tier,
            quantity=quantity,
            unit_price=unit_price,
            total_amount=total_amount,
            payment_reference=payment_reference,
            trace_id=trace_id,
            status="CONFIRMED",
        )
        self._db.add(order)
        self._db.flush()
        return order

    def list_by_user(self, user_id: int) -> list[TicketOrder]:
        return (
            self._db.query(TicketOrder)
            .filter(TicketOrder.user_id == user_id)
            .order_by(TicketOrder.id.desc())
            .all()
        )

    def list_all(self) -> list[TicketOrder]:
        return self._db.query(TicketOrder).order_by(TicketOrder.id.desc()).all()

    def confirmed_ids_for_event(self, event_id: int) -> list[int]:
        rows = (
            self._db.query(TicketOrder.id)
            .filter(TicketOrder.event_id == event_id, TicketOrder.status == "CONFIRMED")
            .order_by(TicketOrder.id)
            .all()
        )
        return [row.id for row in rows]
