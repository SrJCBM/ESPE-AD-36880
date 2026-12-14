from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.security import hash_password
from app.db.models import Base, Event, User

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_and_seed() -> None:
    """Crea las tablas y carga datos iniciales idempotentes para la demostración."""
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        if db.query(User).count() == 0:
            demo_users = [
                User(
                    username="admin",
                    email="admin@ticketvault.ec",
                    full_name="Administrador Demo",
                    hashed_password=hash_password("admin123"),
                ),
                User(
                    username="estudiante",
                    email="estudiante@espe.edu.ec",
                    full_name="Estudiante ESPE",
                    hashed_password=hash_password("espe2026"),
                ),
            ]
            db.add_all(demo_users)

        if db.query(Event).count() == 0:
            demo_events = [
                Event(
                    title="ESPE Tech Summit 2026",
                    venue="Auditorio Principal ESPE - Sangolquí",
                    event_date="2026-12-20 18:00",
                    category="Conferencia",
                    base_price=25.00,
                    total_stock=50,
                    available_stock=50,
                ),
                Event(
                    title="Festival Sinfónico Rock Quito",
                    venue="Teatro Nacional Sucre",
                    event_date="2026-12-28 20:00",
                    category="Concierto",
                    base_price=45.00,
                    total_stock=20,
                    available_stock=20,
                ),
                Event(
                    title="Final Copa Cloud & Microservicios",
                    venue="Coliseo General Rumiñahui",
                    event_date="2027-01-10 19:30",
                    category="Especial",
                    base_price=60.00,
                    total_stock=5,
                    available_stock=1,  # Ideal para demostrar concurrencia con último boleto
                ),
            ]
            db.add_all(demo_events)

        db.commit()
    finally:
        db.close()
