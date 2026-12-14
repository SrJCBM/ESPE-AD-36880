from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_current_user, get_event_service
from app.db.models import User
from app.schemas.schemas import EventCreateRequest, EventResponse
from app.services.event_service import EventService

router = APIRouter(prefix="/api/v1/events", tags=["Eventos"])


@router.get("", response_model=list[EventResponse])
def list_events(event_service: EventService = Depends(get_event_service)):
    return event_service.list_events()


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    current_user: User = Depends(get_current_user),
    event_service: EventService = Depends(get_event_service),
):
    return event_service.create_event(
        title=payload.title,
        venue=payload.venue,
        event_date=payload.event_date,
        category=payload.category,
        base_price=payload.base_price,
        total_stock=payload.total_stock,
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, event_service: EventService = Depends(get_event_service)):
    return event_service.get_event(event_id)
