from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_current_user, get_purchase_service
from app.db.models import User
from app.domain.strategies import SimulatedPaymentGateway, get_pricing_strategy
from app.schemas.schemas import OrderResponse, PurchaseRequest
from app.services.purchase_service import PurchaseService

router = APIRouter(prefix="/api/v1/orders", tags=["Órdenes y Compras"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def purchase_tickets(
    payload: PurchaseRequest,
    current_user: User = Depends(get_current_user),
    purchase_service: PurchaseService = Depends(get_purchase_service),
):
    return purchase_service.purchase_tickets(
        user_id=current_user.id,
        username=current_user.username,
        event_id=payload.event_id,
        quantity=payload.quantity,
        pricing_strategy=get_pricing_strategy(payload.tier),
        payment_gateway=SimulatedPaymentGateway(),
    )


@router.get("/my", response_model=list[OrderResponse])
def list_my_orders(
    current_user: User = Depends(get_current_user),
    purchase_service: PurchaseService = Depends(get_purchase_service),
):
    return purchase_service.list_user_orders(current_user.id)
