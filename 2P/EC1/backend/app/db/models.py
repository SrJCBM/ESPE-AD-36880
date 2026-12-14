from sqlalchemy import CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import DeclarativeBase, relationship

DEMO_EVENT_CATEGORY = "Laboratorio"


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    orders = relationship("TicketOrder", back_populates="user")


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    venue = Column(String(150), nullable=False)
    event_date = Column(String(40), nullable=False)
    category = Column(String(60), nullable=False, default="Concierto")
    base_price = Column(Float, nullable=False)
    total_stock = Column(Integer, nullable=False)
    available_stock = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # ==========================================================================
    # PROPIEDAD ACID: Consistencia (Consistency)
    # Restricciones a nivel de motor de base de datos que garantizan invariantes
    # de negocio: nunca habrá stock negativo ni precios inválidos.
    # ==========================================================================
    __table_args__ = (
        CheckConstraint("available_stock >= 0", name="ck_event_available_stock_non_negative"),
        CheckConstraint("total_stock >= 0", name="ck_event_total_stock_non_negative"),
        CheckConstraint("available_stock <= total_stock", name="ck_event_stock_bounds"),
        CheckConstraint("base_price > 0", name="ck_event_positive_price"),
    )

    orders = relationship("TicketOrder", back_populates="event")


class TicketOrder(Base):
    __tablename__ = "ticket_orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    tier = Column(String(30), nullable=False)  # standard | vip | student
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    payment_reference = Column(String(80), nullable=False)
    trace_id = Column(String(64), nullable=True)
    status = Column(String(30), nullable=False, default="CONFIRMED")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_positive_quantity"),
        CheckConstraint("total_amount >= 0", name="ck_order_non_negative_amount"),
    )

    user = relationship("User", back_populates="orders")
    event = relationship("Event", back_populates="orders")
