from app.core.exceptions import ResourceNotFoundException
from app.core.telemetry import logger, tracer
from app.db.models import Event
from app.domain.interfaces import EventCreatorProtocol, EventReaderProtocol


# ==============================================================================
# PRINCIPIO SOLID: S - Single Responsibility Principle (SRP)
# PRINCIPIO SOLID: I - Interface Segregation Principle (ISP)
# EventService utiliza EventReaderProtocol para consultas de catálogo.
# ==============================================================================
class EventService:
    def __init__(
        self,
        event_reader: EventReaderProtocol,
        event_writer: EventCreatorProtocol,
    ):
        self._reader = event_reader
        self._writer = event_writer

    def list_events(self) -> list[Event]:
        with tracer.start_as_current_span("events.list"):
            return self._reader.list_all()

    def get_event(self, event_id: int) -> Event:
        with tracer.start_as_current_span("events.get") as span:
            span.set_attribute("event.id", event_id)
            event = self._reader.get_by_id(event_id)
            if not event:
                raise ResourceNotFoundException(f"Evento con id={event_id} no encontrado")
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
        with tracer.start_as_current_span("events.create") as span:
            event = self._writer.create_event(
                title=title,
                venue=venue,
                event_date=event_date,
                category=category,
                base_price=base_price,
                total_stock=total_stock,
            )
            span.set_attribute("event.id", event.id)
            logger.info(
                f"Nuevo evento creado: '{event.title}' (stock={event.total_stock})",
                extra={"event.name": "event_created", "event.id": event.id},
            )
            return event
