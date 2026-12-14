from datetime import datetime
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=4, max_length=100)


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class EventCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    venue: str = Field(..., min_length=3, max_length=150)
    event_date: str = Field(..., min_length=4, max_length=40)
    category: str = Field(default="Conferencia", pattern="^(Conferencia|Concierto|Especial)$")
    base_price: float = Field(..., gt=0, le=5000)
    total_stock: int = Field(..., ge=1, le=1000)


class EventResponse(BaseModel):
    id: int
    title: str
    venue: str
    event_date: str
    category: str
    base_price: float
    total_stock: int
    available_stock: int

    class Config:
        from_attributes = True


class PurchaseRequest(BaseModel):
    event_id: int
    quantity: int = Field(..., ge=1, le=20)
    tier: str = Field(default="standard", pattern="^(standard|vip|student)$")


class OrderResponse(BaseModel):
    id: int
    user_id: int
    event_id: int
    tier: str
    quantity: int
    unit_price: float
    total_amount: float
    payment_reference: str
    trace_id: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
